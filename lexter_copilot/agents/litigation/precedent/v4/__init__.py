import json
from datetime import datetime
from typing import Dict, List, Optional

from sklearn.metrics.pairwise import cosine_similarity

from lexter_copilot.agents import base
from lexter_copilot.agents.litigation.precedent.court_link import DEPARA
from lexter_copilot.agents.litigation.precedent.precedent_utils import request_precedent
from lexter_copilot.agents.litigation.precedent.schemas import AgentInput, AgentOutput, Precedent
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.external_services.lexter_nlp_light.s3 import get_presigned_url_from_location, upload_object
from lexter_copilot.logic.create_embeddings import create_embedding_chunked
from lexter_copilot.schemas import BaseAction, LiteLLMMetadata
from lexter_copilot.schemas.base import HeaderArgs
from lexter_copilot.schemas.skills import ProcessSkillInput, ProcessSkillOutput, SuccessProcessSkillOutput
from lexter_copilot.skills.piece_sections import prepare_and_execute_single_prompt, wait_multiple_execution

MAX_CASE_BREAKDOWN_LENGTH = 10000


class Agent(base.BaseAgent):
    def __init__(self):
        super().__init__(agent_location="litigation/precedent/v4")

    def skill_predict(
        self,
        input_: ProcessSkillInput,
    ) -> ProcessSkillOutput:
        query_cfg = self.agent_prompts["QUERY_MAKER"]
        query_pick_cfg = self.agent_prompts["QUERY_PICK"]
        summarize_cfg = self.agent_prompts["CASE_BREAKDOWN_SUMMARIZER"]

        payload = AgentInput.model_validate(input_.payload)
        case_breakdown = payload.case_breakdown
        court_code = payload.court_code

        min_date = payload.min_date
        queries = []

        max_juris = 15

        replace_map = {
            "{{case_breakdown}}": case_breakdown,
            "{{current_date}}": datetime.now().strftime("%Y-%m-%d (ISO format)"),
        }

        # Add case breakdown summarization if too long
        if len(case_breakdown) > MAX_CASE_BREAKDOWN_LENGTH:
            summarize_exec = prepare_and_execute_single_prompt(
                self.sfn_client,
                summarize_cfg,
                input_,
                replace_map,
                base_agent=self,
            )
            result_summary = wait_multiple_execution(self.sfn_client, [summarize_exec], use_multithread=True)
            case_breakdown = result_summary["case_breakdown_summarizer"]
            replace_map.update({"{{case_breakdown}}": case_breakdown})

        query_exec = prepare_and_execute_single_prompt(
            self.sfn_client,
            query_cfg,
            input_,
            replace_map,
            base_agent=self,
        )
        result_query = wait_multiple_execution(self.sfn_client, [query_exec], use_multithread=True)

        replace_map.update({"{{query_maker}}": result_query["query_maker"]})

        query_pick_exec = prepare_and_execute_single_prompt(self.sfn_client, query_pick_cfg, input_, replace_map, base_agent=self)
        result_query_pick = wait_multiple_execution(self.sfn_client, [query_pick_exec], use_multithread=True)
        result_query_pick = result_query_pick["query_pick"].replace("\n", "").replace("`", "")
        logger.info(f"Query 1: {result_query_pick}")

        replace_map.update({"{{query_pick}}": result_query_pick})
        queries.append(result_query_pick)

        response = request_precedent(
            input_,
            result_query_pick,
            limit=50,
            search_on=["headnote"],
            court_code=court_code,
            min_date=min_date,
            sort_field=["order_date", "juit_id"],
            sort_direction=["desc", "desc"],
        )
        if isinstance(response, ProcessSkillOutput):
            return response
        response = self._filter_valid_precedents(response)

        response, queries = self._get_additional_precedents(
            response=response,
            replace_map=replace_map,
            court_code=court_code,
            min_date=min_date,
            input_=input_,
            queries=queries,
        )

        # Caso não tenha nenhuma, já retorna a mensagem
        if len(response) == 0:
            output = SuccessProcessSkillOutput(
                execution_id=input_.execution_id,
                payload={"precedents": []},
            )
            return output

        extra_body = prepare_extra_body(input_.header_args)
        response = embedding_juris(response, case_breakdown, max_juris, extra_body)

        # Create score
        score_execs = []
        for i, juris in enumerate(response):
            score_cfg = self.load_prompts()["SCORE"]
            headnote = self._prepare_juris_headnote(juris)
            replace_map.update({"{{headnote}}": headnote})
            score_result = prepare_and_execute_single_prompt(
                self.sfn_client,
                score_cfg,
                input_,
                replace_map,
                base_agent=self,
                use_proxy=True,
            )
            score_execs.append({i: score_result["score"]})
        scores = wait_multiple_execution(self.sfn_client, score_execs, use_multithread=True)

        response = update_precedent_scores(response, scores)

        # Schema
        precedents = []
        for juris in response:
            juris = process_juris_urls(juris, self.s3_client)
            precedents.append(Precedent.model_validate(juris))

        agent_output = AgentOutput.model_validate({"precedents": precedents, "queries": queries})

        output = SuccessProcessSkillOutput(
            execution_id=input_.execution_id,
            payload=agent_output.model_dump(),
        )

        return output

    def _prepare_juris_headnote(self, juris: dict) -> str:
        fields = {
            "order_date": "Data do Julgamento",
            "court_code": "Tribunal",
            "judgment_body": "Órgão Julgador",
            "headnote": "Ementa",
            "document_type": "Tipo de Documento",
        }

        headnote = ""
        for field, label in fields.items():
            if field in juris and juris[field]:
                headnote += f"{label}: {juris[field]}\n"

        return headnote

    def _query_simplifier_func(
        self,
        replace_map: Dict[str, str],
        search_on: str,
        court_code: List[str],
        min_date: Optional[str],
        sort_field: Optional[str],
        sort_direction: Optional[str],
        input_: ProcessSkillInput,
    ) -> tuple[str, List[dict]]:
        agent_prompts = self.load_prompts()
        query_simplifier_cfg = agent_prompts["QUERY_SIMPLIFIER"]
        query_simplifier_exec = prepare_and_execute_single_prompt(
            self.sfn_client,
            query_simplifier_cfg,
            input_,
            replace_map,
            base_agent=self,
        )
        result_query_simplifier = wait_multiple_execution(self.sfn_client, [query_simplifier_exec], use_multithread=True)
        result_query_simplifier = result_query_simplifier["query_simplifier"]

        response = request_precedent(
            input_,
            result_query_simplifier,
            limit=50,
            search_on=search_on,
            court_code=court_code,
            min_date=min_date,
            sort_field=sort_field,
            sort_direction=sort_direction,
        )

        return result_query_simplifier, response

    def _filter_valid_precedents(self, response: List[dict]) -> List[dict]:
        """Filter out precedents that don't have valid headnotes or CNJ numbers."""
        valid_precedents = [juris for juris in response if juris["headnote"] and juris["cnj_unique_number"]]
        return valid_precedents

    def _get_additional_precedents(
        self,
        response: List[dict],
        replace_map: Dict[str, str],
        court_code: List[str],
        min_date: Optional[str],
        input_: ProcessSkillInput,
        queries: List[str],
    ) -> tuple[List[dict], List[str]]:
        if len(response) <= 40:
            query, new_response = self._query_simplifier_func(
                replace_map=replace_map,
                search_on=["headnote", "full_text"],
                court_code=court_code,
                min_date=min_date,
                sort_field=["order_date", "juit_id"],
                sort_direction=["desc", "desc"],
                input_=input_,
            )

            if isinstance(new_response, ProcessSkillOutput):
                logger.warning("Não foi possível fazer o segundo request.")
            else:
                logger.info(f"Query 2: {query}")
                queries.append(query)
                new_response = self._filter_valid_precedents(new_response)
                response.extend([resp for resp in new_response if resp["headnote"] not in [r["headnote"] for r in response]])

            if len(response) <= 60:
                replace_map.update({"{{query_pick}}": query})
                query, new_response = self._query_simplifier_func(
                    replace_map=replace_map,
                    search_on=["headnote", "full_text"],
                    court_code=court_code,
                    min_date=min_date,
                    sort_field=["order_date", "juit_id"],
                    sort_direction=["desc", "desc"],
                    input_=input_,
                )

                if isinstance(new_response, ProcessSkillOutput):
                    logger.warning("Não foi possível fazer o segundo request.")
                else:
                    logger.info(f"Query 3: {query}")
                    queries.append(query)
                    new_response = self._filter_valid_precedents(new_response)
                    response.extend([resp for resp in new_response if resp["headnote"] not in [r["headnote"] for r in response]])

        return response, queries


def embedding_juris(response: List[dict], case_breakdown: str, max_juris: int, extra_body: Optional[dict] = None) -> List[dict]:
    """
    Process jurisprudence documents and return the most relevant ones based on embedding similarity.

    Args:
        response: List of jurisprudence documents
        case_breakdown: Case description text
        max_juris: Maximum number of documents to return
        extra_body: Optional metadata to pass to embedding API

    Returns:
        List of most relevant jurisprudence documents
    """
    logger.info("Processing Embedding")

    # Split long texts into chunks with overlap
    headnote_chunks = []
    doc_ids = []
    CHUNK_SIZE = 18000
    OVERLAP_SIZE = 5000
    MAX_TEXT_LENGTH = 23000

    # Process each jurisprudence document
    for doc in response:
        headnote = doc["headnote"]
        doc_id = doc["cnj_unique_number"]

        # For very long texts, split into overlapping chunks
        if len(headnote) > MAX_TEXT_LENGTH:
            chunks = split_text_into_chunks(headnote, CHUNK_SIZE, OVERLAP_SIZE)
            headnote_chunks.extend(chunks)
            doc_ids.extend([doc_id] * len(chunks))
        else:
            headnote_chunks.append(headnote)
            doc_ids.append(doc_id)

    # Get embeddings for headnotes and case
    headnote_embeddings = create_embedding_chunked(headnote_chunks, extra_body)
    case_embeddings = create_embedding_chunked([case_breakdown], extra_body)

    # Calculate similarities and get indices of most similar chunks
    similarity_scores = cosine_similarity(case_embeddings, headnote_embeddings).flatten()
    sorted_indices = (-similarity_scores).argsort()

    # Get unique document IDs in order of similarity
    seen_ids = set()
    ordered_unique_ids = []
    for idx in sorted_indices:
        doc_id = doc_ids[idx]
        if doc_id not in seen_ids:
            seen_ids.add(doc_id)
            ordered_unique_ids.append(doc_id)

    # Take only requested number of documents
    top_doc_ids = ordered_unique_ids[:max_juris]

    # Build final response with full documents
    doc_lookup = {doc["cnj_unique_number"]: doc for doc in response}
    result = [doc_lookup[doc_id] for doc_id in top_doc_ids]

    logger.info("Embedding processing completed")
    return result


def split_text_into_chunks(text: str, chunk_size: int, overlap_size: int) -> List[str]:
    """Helper function to split text into overlapping chunks"""
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start = end - overlap_size
    return chunks


def prepare_extra_body(header_args: HeaderArgs, base_action: Optional[BaseAction] = None) -> Optional[dict]:
    if header_args:
        metadata = LiteLLMMetadata(
            trace_id=header_args.request_id, session_id=header_args.session_id, trace_user_id=header_args.user_id, tags=cfg.langfuse.tags
        )
        if base_action:
            metadata.tags += [base_action.id]
        extra_body = {"metadata": metadata.model_dump(exclude_none=True)}
    else:
        extra_body = None

    return extra_body


def update_precedent_scores(response: List[dict], scores: Dict[str, str]) -> List[dict]:
    for idx, score_str in scores.items():
        try:
            # Parse the cleaned JSON result
            score_dict = clean_and_parse_score(score_str)
            response[idx].update({"score": score_dict["score"], "score_reason": score_dict["razao"]})
        except (json.JSONDecodeError, KeyError) as e:
            # If parsing fails, set default values and log error
            logger.error(f"Failed to parse precedent score for index {idx}: {str(e)}")
            response[idx].update(
                {"score": "Baixa", "score_reason": "Não foi possível avaliar a relevância desta jurisprudência devido a um erro técnico"}
            )
    return response


def clean_and_parse_score(score_str: str) -> dict:
    """Extract and parse JSON string between ```json/``` or ```/``` markers"""
    start_json = score_str.find("```json")
    start_plain = score_str.find("```")

    if start_json == -1 and start_plain == -1:
        json_str = score_str
    else:
        if start_json != -1:
            start = start_json + 7  # Length of ```json
        else:
            start = start_plain + 3  # Length of ```

        end = score_str.find("```", start)
        if end == -1:
            json_str = score_str[start:].strip()
        else:
            json_str = score_str[start:end].strip()

    return json.loads(json_str)


def test_clean_score_str():
    score_str = '```json\n{\n    "razao": "A jurisprudência possui relevância média para o caso do cliente. Embora a decisão seja de 2018 (fora do período ideal de 2 anos), há significativa similaridade fática com o caso analisado, envolvendo publicidade enganosa em serviços educacionais, violação de direitos do consumidor e responsabilidade civil. O acórdão aborda temas como publicidade enganosa, direitos básicos do consumidor e danos morais, que são centrais no caso do cliente. A origem é de um Tribunal de Justiça (TJPR), o que confere credibilidade à decisão. A fundamentação jurídica é robusta, citando artigos do CDC e discutindo aspectos como publicidade enganosa e expectativas frustradas do consumidor.",\n    "score": "Média"\n}\n```'
    score_dict = clean_and_parse_score(score_str)
    assert score_dict["score"] == "Média"

    score_str = 'Após analisar cuidadosamente o caso do cliente e a ementa da jurisprudência, apresento a seguinte análise:\n\n```json\n{\n    "razao": "A jurisprudência possui relevância média, pois apresenta alguns elementos importantes para o caso em análise. Embora trate de um caso de cartão de crédito e não de curso de capacitação, há pontos convergentes como: responsabilidade objetiva do fornecedor (art. 14 do CDC), proteção ao consumidor, reconhecimento de falha na prestação de serviço, e condenação em danos morais. O acórdão é recente (2022), de tribunal estadual, com fundamentação robusta sobre direitos do consumidor. Contribui parcialmente para a argumentação jurídica do caso, especialmente nos aspectos de responsabilidade civil e proteção consumerista.",\n    "score": "Média"\n}\n```\n\nA classificação como relevância "Média" se justifica porque:\n\n1. Similaridade fática parcial (relação de consumo)\n2. Decisão recente (2022)\n3. Origem de tribunal estadual\n4. Fundamentação jurídica aplicável, especialmente sobre CDC\n5. Resultado que contribui para a argumentação, mesmo não sendo idêntico ao caso\n\nEmbora não seja uma correspondência perfeita, oferece subsídios jurídicos relevantes para a fundamentação da tese do cliente.'
    score_dict = clean_and_parse_score(score_str)
    assert score_dict["score"] == "Média"

    score_str = '```\n{\n    "razao": "A jurisprudência possui relevância média para o caso do cliente. Embora a decisão seja de 2018 (fora do período ideal de 2 anos), há significativa similaridade fática com o caso analisado, envolvendo publicidade enganosa em serviços educacionais, violação de direitos do consumidor e responsabilidade civil. O acórdão aborda temas como publicidade enganosa, direitos básicos do consumidor e danos morais, que são centrais no caso do cliente. A origem é de um Tribunal de Justiça (TJPR), o que confere credibilidade à decisão. A fundamentação jurídica é robusta, citando artigos do CDC e discutindo aspectos como publicidade enganosa e expectativas frustradas do consumidor.",\n    "score": "Média"\n}\n```'
    score_dict = clean_and_parse_score(score_str)
    assert score_dict["score"] == "Média"


def process_juris_urls(juris: dict, s3_client) -> dict:
    juris.update({"url": juris["rimor_url"]})

    location_headnote = upload_object(s3_client, juris["headnote"], bucket=cfg.BUCKET_ML_WORKER)
    presigned_url_location_headnote = get_presigned_url_from_location(s3_client, location_headnote, expiration=60 * 60 * 24)
    juris["headnote"] = presigned_url_location_headnote

    if juris["court_code"] in DEPARA:
        juris["url_court"] = DEPARA[juris["court_code"]].replace("{{processo}}", juris["cnj_unique_number"])
    else:
        juris["url_court"] = None

    if juris["full_text"] is not None:
        location = upload_object(s3_client, juris["full_text"], bucket=cfg.BUCKET_ML_WORKER)
        presigned_url_location = get_presigned_url_from_location(s3_client, location, expiration=60 * 60 * 24)
        juris["full_text"] = {"location": location, "presigned_url_location": presigned_url_location}

    return juris


if __name__ == "__main__":
    from lexter_copilot.experiments.utils import try_get_execution_data
    from tests import samples as smp

    agent = Agent()
    self = agent

    request_id = "eca32941-76ae-4155-a731-327a661d4d7b"
    if request_id:
        input_, output = try_get_execution_data(request_id)
    else:
        payload = {
            "case_breakdown": "Contribuição para o PIS/Pasep Período de apuração: 01/01/2003 a 31/12/2005 RECURSO DE OFÍCIO. DECADÊNCIA - OCORRÊNCIA - LANÇAMENTO POR HOMOLOGAÇÃO. Aplica-se o § 4º do Art. 150 do Código Tributário Nacional - CTN,",
            "court_code": ["CARF"],
        }
        agent_input = AgentInput.model_validate(payload)
        header_args = smp.HEADER_ARGS
        input_ = ProcessSkillInput(
            skill_id="precedent",
            payload=agent_input.model_dump(),
            header_args=header_args,
        )

    output = agent.skill_predict(input_)
    output.model_dump()
