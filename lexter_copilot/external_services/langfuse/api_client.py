from typing import List, Optional

from langfuse.client import Langfuse

from lexter_copilot.core.config import cfg


class LangfuseClient:
    def __init__(self):
        self.client = Langfuse(
            public_key=cfg.secrets.LANGFUSE_PUBLIC_KEY_SECRET_KEY.get_secret_value(),
            secret_key=cfg.secrets.LANGFUSE_SECRET_KEY_SECRET_KEY.get_secret_value(),
            host=cfg.langfuse.base_url,
        )

    def create_prompt(self, name: str, prompt: str, version: str = "1.0.0", tags: List[str] = None) -> str:
        """Cria um novo prompt no Langfuse"""
        # TODO: Implementar criação de prompt

    def get_prompt(self, name: str, version: Optional[str] = None, label: Optional[str] = None) -> Optional[str]:
        """Recupera um prompt do Langfuse"""
        return self.client.get_prompt(name, version=version, label=label)

    def get_compiled_prompt(
        self, name: str, version: Optional[str] = None, label: Optional[str] = None, variables: Optional[dict] = None
    ) -> Optional[str]:
        """Recupera um prompt compilado do Langfuse"""
        prompt = self.get_prompt(name, version, label)
        return self.compile_prompt(prompt, variables)

    def compile_prompt(self, prompt: str, variables: Optional[dict] = None) -> Optional[str]:
        """Compila um prompt com variáveis"""
        return prompt.compile(**variables)

    def update_prompt(self, name: str, prompt: str, version: str) -> str:
        """Atualiza um prompt existente"""
        # TODO: Implementar atualização de prompt

    def promote_prompt(self, name: str, from_version: str, to_version: str) -> bool:
        """Promove um prompt de uma versão para outra"""
        # TODO: Implementar promoção de prompt


if __name__ == "__main__":
    langfuse = LangfuseClient()
    prompt = langfuse.get_prompt(name="negotiation_agent", label="latest")
    prompt_compiled = langfuse.compile_prompt(prompt, variables={"_memory_REQUESTER_INFO": "{{/memory/REQUESTER_INFO}}"})
    print(prompt_compiled)
