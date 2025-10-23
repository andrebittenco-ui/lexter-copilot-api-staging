"""
Memory piece para análise de coleção de claims.
"""

import json
from collections import defaultdict
from datetime import datetime, timedelta
from textwrap import dedent
from typing import Dict, List, Optional

from lexter_copilot.external_services.laas_core.schemas.claims import (
    Assignee,
    BenefitType,
    Claim,
    ClaimStage,
    ClaimStatus,
    ClaimType,
    LeadSource,
    Platform,
    Requester,
    Tag,
)
from lexter_copilot.memory.base import BaseMemoryPiece, MemoryKey
from lexter_copilot.services.claims_analysis.schemas import ClaimsAnalysisStats, ClaimTypeStats, HourlyDistribution, SourceStats
from lexter_copilot.services.data_lake.client import DataLakeClient


class ClaimsAnalysisMemoryPiece(BaseMemoryPiece):
    """Memory piece para análise de coleção de claims."""

    key: MemoryKey = MemoryKey.CLAIMS_ANALYSIS
    partner_id: str
    time_window_hours: int = 24
    _analysis_claims: Optional[List[Claim]] = None
    _stats: Optional[ClaimsAnalysisStats] = None
    _last_update: Optional[datetime] = None

    @property
    def analysis_claims(self) -> List[Claim]:
        """Get analysis claims, loading if not loaded yet"""
        if not self._is_loaded:
            self.load()
        return self._analysis_claims if self._analysis_claims is not None else []

    @property
    def stats(self) -> Optional[ClaimsAnalysisStats]:
        """Get computed stats, loading if not loaded yet"""
        if not self._is_loaded:
            self.load()
        return self._stats

    @property
    def total_claims(self) -> int:
        """Get total number of analysis claims"""
        return len(self.analysis_claims)

    @property
    def has_data(self) -> bool:
        """Check if we have analysis data"""
        return self.total_claims > 0

    @property
    def period_info(self) -> str:
        """Get human-readable period information"""
        if not self.stats:
            return "Sem dados"

        start = self.stats.period_start
        end = self.stats.period_end

        if self.time_window_hours <= 1:
            return f"Atividade na última hora ({start.strftime('%H:%M')} - {end.strftime('%H:%M')})"
        elif self.time_window_hours <= 12:
            return f"Atividade nas últimas {self.time_window_hours}h ({start.strftime('%H:%M')} - {end.strftime('%H:%M')})"
        elif self.time_window_hours <= 24:
            return f"Atividade nas últimas {self.time_window_hours}h ({start.strftime('%d/%m %H:%M')} - {end.strftime('%d/%m %H:%M')})"
        else:
            days = self.time_window_hours // 24
            return f"Atividade nos últimos {days} dias ({start.strftime('%d/%m')} - {end.strftime('%d/%m')})"

    def load(self, overwrite: bool = False) -> None:
        """Load analysis claims and compute statistics"""
        if self._is_loaded and not overwrite:
            self._log.info("Already loaded, skipping")
            return

        self._log.debug(f"Loading claims with recent activity for partner {self.partner_id}")

        # Calculate time window
        end_time = datetime.now()
        start_time = end_time - timedelta(hours=self.time_window_hours)

        try:
            # Initialize data lake client
            data_lake_client = DataLakeClient()

            # SQL query to get claims with recent last_contact (all stages)
            query = """
            SELECT
                _id,
                partner_id,
                stage,
                status,
                type,
                benefit,
                requester,
                assignees,
                created_at,
                last_contact,
                last_received_message_at,
                last_sent_message_at,
                tags,
                unread_messages,
                unresponded_messages,
                unread_count,
                lead_source,
                abandonment,
                ai_enabled,
                last_note_content,
                last_message,
                current_agent,
                stage_updated_at,
                signed_documents
            FROM {{CLAIMS_TABLE}}
            WHERE partner_id = '{partner_id}'
                AND last_contact IS NOT NULL
                AND last_contact >= '{start_time}'
                AND last_contact <= '{end_time}'
            ORDER BY last_contact DESC
            """.format(
                partner_id=self.partner_id, start_time=start_time.strftime("%Y-%m-%d %H:%M:%S"), end_time=end_time.strftime("%Y-%m-%d %H:%M:%S")
            )

            # Execute query
            df = data_lake_client.execute_query_from_string(query)

            # Convert DataFrame to Claim objects
            self._analysis_claims = self._convert_dataframe_to_claims(df)

            # Initialize with empty list if None was returned
            if self._analysis_claims is None:
                self._log.warning("No claims with recent activity received from data lake, initializing with empty list")
                self._analysis_claims = []

            # Compute statistics
            self._stats = self._compute_stats(self._analysis_claims, start_time, end_time)
            self._last_update = datetime.now()

            self._is_loaded = True
            self._log.info(f"Claims with recent activity loaded successfully: {len(self._analysis_claims)} claims")

        except Exception as e:
            self._log.error(f"Error loading claims with recent activity: {str(e)}")
            # Initialize with empty data on error
            self._analysis_claims = []
            self._stats = ClaimsAnalysisStats(
                total_claims=0, period_start=start_time, period_end=end_time, interesting_facts=["Erro ao carregar dados de atividade"]
            )
            self._is_loaded = True

    def _compute_stats(self, claims: List[Claim], start_time: datetime, end_time: datetime) -> ClaimsAnalysisStats:
        """Compute comprehensive statistics from claims"""

        if not claims:
            return ClaimsAnalysisStats(
                total_claims=0, period_start=start_time, period_end=end_time, interesting_facts=["Nenhum claim com atividade no período"]
            )

        # Count by claim type
        type_counts = defaultdict(int)
        for claim in claims:
            claim_type = str(claim.type) if claim.type else "UNKNOWN"
            type_counts[claim_type] += 1

        # Count by source (using lead_source platform or stage as fallback)
        source_counts = defaultdict(int)
        for claim in claims:
            if claim.lead_source and claim.lead_source.platform:
                source = str(claim.lead_source.platform).upper()
            else:
                source = str(claim.stage) if claim.stage else "UNKNOWN"
            source_counts[source] += 1

        # Count by hour (using last_contact for recent activity)
        hourly_counts = defaultdict(int)
        for claim in claims:
            # Use last_contact since that's what we're filtering by
            timestamp_str = claim.last_contact
            if timestamp_str:
                try:
                    # Parse the timestamp string to get hour
                    if isinstance(timestamp_str, str):
                        # Handle different possible datetime formats
                        timestamp_str = timestamp_str.replace("T", " ").split(".")[0]  # Remove microseconds if present
                        dt = datetime.strptime(timestamp_str, "%Y-%m-%d %H:%M:%S")
                    else:
                        dt = timestamp_str
                    hour = dt.hour
                    hourly_counts[hour] += 1
                except (ValueError, TypeError, AttributeError):
                    # If parsing fails, try with created_at as fallback
                    created_at_str = claim.created_at
                    if created_at_str:
                        try:
                            if isinstance(created_at_str, str):
                                created_at_str = created_at_str.replace("T", " ").split(".")[0]
                                dt = datetime.strptime(created_at_str, "%Y-%m-%d %H:%M:%S")
                            else:
                                dt = created_at_str
                            hour = dt.hour
                            hourly_counts[hour] += 1
                        except (ValueError, TypeError, AttributeError):
                            continue

        total = len(claims)

        # Convert to stats objects
        claim_types = [
            ClaimTypeStats(name=name, count=count, percentage=round(count / total * 100, 1))
            for name, count in sorted(type_counts.items(), key=lambda x: x[1], reverse=True)
        ]

        sources = [
            SourceStats(source=source, count=count, percentage=round(count / total * 100, 1))
            for source, count in sorted(source_counts.items(), key=lambda x: x[1], reverse=True)
        ]

        hourly_distribution = [HourlyDistribution(hour=hour, count=count) for hour, count in sorted(hourly_counts.items())]

        # Find peak hour
        peak_hour = None
        peak_count = None
        if hourly_counts:
            peak_hour = max(hourly_counts.keys(), key=lambda h: hourly_counts[h])
            peak_count = hourly_counts[peak_hour]

        # Generate interesting facts
        interesting_facts = self._generate_interesting_facts(total, claim_types, sources, hourly_counts, peak_hour, peak_count)

        return ClaimsAnalysisStats(
            total_claims=total,
            period_start=start_time,
            period_end=end_time,
            claim_types=claim_types,
            sources=sources,
            hourly_distribution=hourly_distribution,
            peak_hour=peak_hour,
            peak_count=peak_count,
            interesting_facts=interesting_facts,
        )

    def _generate_interesting_facts(
        self,
        total: int,
        claim_types: List[ClaimTypeStats],
        sources: List[SourceStats],
        hourly_counts: Dict[int, int],
        peak_hour: Optional[int],
        peak_count: Optional[int],
    ) -> List[str]:
        """Generate interesting facts about the analysis data"""
        facts = []

        # Volume insights
        facts.append(self._get_volume_fact(total))

        # Peak hour insights
        if peak_hour is not None and peak_count and peak_count > 1:
            facts.append(f"Pico às {peak_hour:02d}h com {peak_count} casos")

        # Claim type insights
        if claim_types:
            top_type = claim_types[0]
            if top_type.percentage > 60:
                facts.append(f"{top_type.name} dominou com {top_type.percentage}%")

        # Source distribution insights
        if sources and len(sources) > 1:
            facts.append(self._get_source_fact(sources))

        # Time period context
        facts.append(self._get_period_fact())

        return facts[:4]  # Limit to 4 key facts

    def _get_volume_fact(self, total: int) -> str:
        """Generate volume-based fact"""
        if total == 0:
            return "Período tranquilo - nenhum claim em análise"
        elif total == 1:
            return "Apenas 1 claim em análise"
        elif total < 10:
            return f"Volume baixo - {total} claims"
        elif total > 50:
            return f"Volume alto - {total} claims em análise!"
        else:
            return f"{total} claims em análise"

    def _get_source_fact(self, sources: List[SourceStats]) -> str:
        """Generate source distribution fact"""
        top_source = sources[0]
        if top_source.percentage > 80:
            return f"{top_source.source} disparou com {top_source.percentage}%"
        else:
            return f"Distribuição: {top_source.source} ({top_source.percentage}%)"

    def _get_period_fact(self) -> str:
        """Generate time period fact"""
        if self.time_window_hours <= 1:
            return "Atividade da última hora"
        elif self.time_window_hours >= 168:  # 1 week
            return "Atividade da semana completa"
        else:
            return f"Atividade das últimas {self.time_window_hours}h"

    def get_info(self) -> str:
        """Format claims analysis information for display"""
        if not self.has_data:
            return dedent(
                f"""
                ANÁLISE DE ATIVIDADE:
                ```
                Período: {self.period_info}
                Status: Nenhum claim com atividade
                ```
                """
            ).strip()

        stats = self.stats
        if not stats:
            return "ANÁLISE DE ATIVIDADE: Erro ao processar estatísticas"

        # Format claim types
        types_str = "\n".join([f"  • {ct.name}: {ct.count} ({ct.percentage}%)" for ct in stats.claim_types[:5]])  # Top 5

        # Format sources
        sources_str = "\n".join([f"  • {src.source}: {src.count} ({src.percentage}%)" for src in stats.sources[:3]])  # Top 3

        # Format interesting facts
        facts_str = "\n".join([f"  • {fact}" for fact in stats.interesting_facts])

        info = dedent(
            f"""
            ANÁLISE DE ATIVIDADE:
            ```
            Período: {self.period_info}
            Claims com Atividade: {stats.total_claims}

            Por Tipo:
            {types_str}

            Por Origem/Estágio:
            {sources_str}

            Pico: {stats.peak_hour:02d}h ({stats.peak_count} casos)

            Fatos Interessantes:
            {facts_str}
            ```
            """
        ).strip()

        return info

    def _convert_dataframe_to_claims(self, df) -> List[Claim]:
        """Convert DataFrame from data lake to list of Claim objects"""
        claims = []

        for _, row in df.iterrows():
            try:
                # Parse JSON fields safely
                requester_data = self._safe_json_parse(row.get("requester"), {})
                assignees_data = self._safe_json_parse(row.get("assignees"), [])
                tags_data = self._safe_json_parse(row.get("tags"), [])
                lead_source_data = self._safe_json_parse(row.get("lead_source"), None)
                abandonment_data = self._safe_json_parse(row.get("abandonment"), None)
                last_message_data = self._safe_json_parse(row.get("last_message"), None)
                signed_documents_data = self._safe_json_parse(row.get("signed_documents"), None)

                # Convert to Claim object
                claim = Claim(
                    id=str(row.get("_id", "")),
                    partnerId=str(row.get("partner_id", "")),
                    stage=self._safe_enum_parse(ClaimStage, row.get("stage"), ClaimStage.SCREENING),
                    status=self._safe_enum_parse(ClaimStatus, row.get("status"), ClaimStatus.ACTIVE),
                    type=self._safe_enum_parse(ClaimType, row.get("type"), None),
                    benefit=self._safe_enum_parse(BenefitType, row.get("benefit"), None),
                    requester=self._parse_requester(requester_data),
                    assignees=self._parse_assignees(assignees_data),
                    createdAt=self._safe_datetime_parse(row.get("created_at")),
                    firstContact=self._safe_datetime_parse(row.get("first_contact")),
                    lastContact=self._safe_datetime_parse(row.get("last_contact")),
                    lastReceivedMessageAt=self._safe_datetime_parse(row.get("last_received_message_at")),
                    lastSentMessageAt=self._safe_datetime_parse(row.get("last_sent_message_at")),
                    tags=self._parse_tags(tags_data),
                    unreadMessages=self._safe_bool_parse(row.get("unread_messages")),
                    unrespondedMessages=self._safe_bool_parse(row.get("unresponded_messages")),
                    unreadCount=self._safe_int_parse(row.get("unread_count")),
                    leadSource=self._parse_lead_source(lead_source_data),
                    abandonment=abandonment_data,  # Keep as dict for now
                    aiEnabled=self._safe_bool_parse(row.get("ai_enabled")),
                    lastNoteContent=str(row.get("last_note_content", "")) if row.get("last_note_content") else None,
                    lastMessage=last_message_data,  # Keep as dict for now
                    currentAgent=str(row.get("current_agent", "")) if row.get("current_agent") else None,
                    stageUpdatedAt=self._safe_datetime_parse(row.get("stage_updated_at")),
                    signedDocuments=signed_documents_data,
                )
                claims.append(claim)

            except Exception as e:
                self._log.warning(f"Error converting claim row to object: {e}")
                continue

        return claims

    def _safe_json_parse(self, value, default=None):
        """Safely parse JSON string"""
        if value is None or value == "":
            return default
        try:
            if isinstance(value, str):
                return json.loads(value)
            return value
        except (json.JSONDecodeError, TypeError):
            return default

    def _safe_enum_parse(self, enum_class, value, default=None):
        """Safely parse enum value"""
        if value is None:
            return default
        try:
            return enum_class(value)
        except (ValueError, TypeError):
            return default

    def _safe_datetime_parse(self, value):
        """Safely parse datetime string"""
        if value is None:
            return None
        try:
            if isinstance(value, str):
                return value  # Keep as string for now, matches original API format
            return str(value)
        except (ValueError, TypeError):
            return None

    def _safe_bool_parse(self, value):
        """Safely parse boolean value"""
        if value is None:
            return False
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            return value.lower() in ("true", "1", "yes")
        return bool(value)

    def _safe_int_parse(self, value):
        """Safely parse integer value"""
        if value is None:
            return 0
        try:
            return int(value)
        except (ValueError, TypeError):
            return 0

    def _parse_requester(self, requester_data):
        """Parse requester data to Requester object"""
        if not requester_data:
            return Requester(name="", phone="")

        return Requester(
            name=requester_data.get("name", ""),
            phone=requester_data.get("phone_number", requester_data.get("phone", "")),
            maritalStatus=requester_data.get("marital_status"),
            occupation=requester_data.get("occupation"),
            cpf=requester_data.get("cpf"),
            rg=requester_data.get("rg"),
            email=requester_data.get("email"),
            streetName=requester_data.get("street_name"),
            houseNumber=requester_data.get("house_number"),
            neighborhood=requester_data.get("neighborhood"),
            zipCode=requester_data.get("zip_code"),
            city=requester_data.get("city"),
            state=requester_data.get("state"),
        )

    def _parse_assignees(self, assignees_data):
        """Parse assignees data to list of Assignee objects"""
        if not assignees_data or not isinstance(assignees_data, list):
            return []

        assignees = []
        for assignee_data in assignees_data:
            if isinstance(assignee_data, dict):
                assignees.append(Assignee(id=str(assignee_data.get("id", "")), name=str(assignee_data.get("name", ""))))
        return assignees

    def _parse_tags(self, tags_data):
        """Parse tags data to list of Tag objects"""
        if not tags_data or not isinstance(tags_data, list):
            return []

        tags = []
        for tag_data in tags_data:
            if isinstance(tag_data, dict):
                tags.append(Tag(name=str(tag_data.get("name", "")), slug=str(tag_data.get("slug", "")), color=tag_data.get("color")))
        return tags

    def _parse_lead_source(self, lead_source_data):
        """Parse lead source data to LeadSource object"""
        if not lead_source_data:
            return None

        try:
            return LeadSource(
                platform=self._safe_enum_parse(Platform, lead_source_data.get("platform"), Platform.META),
                conversionId=str(lead_source_data.get("conversion_id", "")),
                utmData=lead_source_data.get("utm_data"),
                reportedEvents=lead_source_data.get("reported_events"),
            )
        except Exception:
            return None


if __name__ == "__main__":
    from lexter_copilot.services.partner_configs.crud import CARREIRA_PARTNER_CONFIG

    partner_id = CARREIRA_PARTNER_CONFIG.partner_id
    memory = ClaimsAnalysisMemoryPiece(partner_id=partner_id, time_window_hours=24)
    self = memory
    print(memory.get_info())
