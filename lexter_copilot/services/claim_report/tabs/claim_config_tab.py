"""Generator for claim config tab content with improved UI."""

import re
from typing import Optional

from lexter_copilot.services.claim_configs.schemas import ClaimConfigDB
from lexter_copilot.services.claim_report.enums import TabStatus
from lexter_copilot.services.claim_report.schemas import ClaimConfigTabData


class ClaimConfigTabGenerator:
    """Generator for enhanced claim config tab content."""

    def __init__(self):
        pass

    def create_tab(self, config: Optional[ClaimConfigDB], error_message: Optional[str] = None) -> ClaimConfigTabData:
        """Create claim config tab with proper status and data."""
        tab_id = "tab_claim_config"

        if error_message:
            return ClaimConfigTabData(
                tab_id=tab_id,
                title="Claim Config",
                status=TabStatus.ERROR,
                error_message=error_message,
                item_count=0,
            )
        elif not config:
            return ClaimConfigTabData(
                tab_id=tab_id,
                title="Claim Config",
                status=TabStatus.EMPTY,
                item_count=0,
            )
        else:
            return ClaimConfigTabData(
                tab_id=tab_id,
                title="Claim Config",
                status=TabStatus.LOADED,
                data=config,
                item_count=1,
            )

    def generate_content(self, config: Optional[ClaimConfigDB]) -> str:
        """Generate enhanced HTML content for claim config data."""
        if not config:
            return '<div class="empty-content"><p>No claim config data available.</p></div>'

        sections = [
            self._generate_basic_info_section(config),
            self._generate_assistant_section(config),
            self._generate_audio_settings_section(config),
            self._generate_benefits_section(config),
            self._generate_dynamic_status_section(config),
            self._generate_classifications_section(config),
        ]

        # Filter out empty sections
        sections = [section for section in sections if section.strip()]

        return f"""
        <div class="claim-config-content">
            <div class="config-header">
                <h3><span class="config-icon">⚙️</span> Configuração do Caso</h3>
                <div class="config-summary">
                    <span class="summary-badge">{config.assistant_persona}</span>
                    <span class="summary-badge {'audio-enabled' if config.prefers_audio else 'audio-disabled'}">
                        {'🔊 Áudio' if config.prefers_audio else '🔇 Texto'}
                    </span>
                </div>
            </div>
            <div class="config-sections">
                {''.join(sections)}
            </div>
        </div>
        """

    def _generate_basic_info_section(self, config: ClaimConfigDB) -> str:
        """Generate basic information section."""
        current_agent = config.current_agent_name or "Não atribuído"

        return f"""
        <div class="config-section">
            <div class="section-header">
                <h4><span class="section-icon">📋</span> Informações Básicas</h4>
            </div>
            <div class="section-content">
                <div class="info-grid">
                    <div class="info-item">
                        <span class="info-label">Partner ID:</span>
                        <span class="info-value">{config.partner_id}</span>
                    </div>
                    <div class="info-item">
                        <span class="info-label">Claim ID:</span>
                        <span class="info-value claim-id">{config.claim_id}</span>
                    </div>
                    <div class="info-item">
                        <span class="info-label">Agente Atual:</span>
                        <span class="info-value agent-name">{current_agent}</span>
                    </div>
                    <div class="info-item">
                        <span class="info-label">Criado em:</span>
                        <span class="info-value">{config.created_at}</span>
                    </div>
                </div>
            </div>
        </div>
        """

    def _generate_assistant_section(self, config: ClaimConfigDB) -> str:
        """Generate assistant persona section."""
        # Map persona names to user-friendly descriptions
        persona_descriptions = {
            "camila_acolhedora": "Camila Acolhedora - Assistente empática e compreensiva",
            "lucia_profissional": "Lúcia Profissional - Assistente formal e técnica",
            "ana_educativa": "Ana Educativa - Assistente didática e explicativa",
        }

        persona_display = persona_descriptions.get(config.assistant_persona, config.assistant_persona)

        return f"""
        <div class="config-section">
            <div class="section-header">
                <h4><span class="section-icon">🤖</span> Assistente Virtual</h4>
            </div>
            <div class="section-content">
                <div class="persona-card">
                    <div class="persona-info">
                        <div class="persona-name">{persona_display}</div>
                        <div class="persona-id">ID: {config.assistant_persona}</div>
                    </div>
                </div>
            </div>
        </div>
        """

    def _generate_audio_settings_section(self, config: ClaimConfigDB) -> str:
        """Generate audio settings section."""
        # Generate audio details section only if audio is enabled
        audio_details_html = ""
        if config.prefers_audio:
            audio_details_html = f"""
                    <div class="audio-details">
                        <div class="audio-item">
                            <span class="audio-label">Idioma:</span>
                            <span class="audio-value">{config.voice_config.language_code}</span>
                        </div>
                        <div class="audio-item">
                            <span class="audio-label">Voz:</span>
                            <span class="audio-value">{config.voice_config.name}</span>
                        </div>
                        <div class="audio-item">
                            <span class="audio-label">Encoding:</span>
                            <span class="audio-value">{config.audio_config.audio_encoding}</span>
                        </div>
                        <div class="audio-item">
                            <span class="audio-label">Perfil de Efeitos:</span>
                            <span class="audio-value">{', '.join(config.audio_config.effects_profile_id) if config.audio_config.effects_profile_id else 'Nenhum'}</span>
                        </div>
                    </div>"""

        return f"""
        <div class="config-section">
            <div class="section-header">
                <h4><span class="section-icon">🔊</span> Configurações de Áudio</h4>
            </div>
            <div class="section-content">
                <div class="audio-settings">
                    <div class="preference-toggle">
                        <span class="toggle-label">Preferência de Comunicação:</span>
                        <span class="toggle-value {'enabled' if config.prefers_audio else 'disabled'}">
                            {('🔊 Áudio Habilitado' if config.prefers_audio else '🔇 Apenas Texto')}
                        </span>
                    </div>
                    {audio_details_html}
                </div>
            </div>
        </div>
        """

    def _generate_benefits_section(self, config: ClaimConfigDB) -> str:
        """Generate benefits classifications section."""
        if not config.benefit_classifications:
            return """
            <div class="config-section">
                <div class="section-header">
                    <h4><span class="section-icon">🎯</span> Classificações de Benefícios</h4>
                </div>
                <div class="section-content">
                    <div class="empty-state">
                        <span class="empty-icon">📋</span>
                        <span class="empty-text">Nenhuma classificação de benefício configurada</span>
                    </div>
                </div>
            </div>
            """

        benefits_html = ""
        for benefit in config.benefit_classifications:
            # Format confidence
            if benefit.confidence is None:
                confidence_display = "N/A"
            elif isinstance(benefit.confidence, str):
                confidence_display = benefit.confidence.capitalize()
            else:
                try:
                    confidence_display = f"{float(benefit.confidence):.2f}%"
                except Exception:
                    confidence_display = str(benefit.confidence)

            benefits_html += f"""
            <div class="benefit-item">
                <div class="benefit-header">
                    <span class="benefit-type">{benefit.benefit_id}</span>
                    <span class="benefit-confidence">{confidence_display}</span>
                </div>
                {f'<div class="benefit-reasoning">{benefit.reasoning}</div>' if benefit.reasoning else ''}
            </div>
            """

        return f"""
        <div class="config-section">
            <div class="section-header">
                <h4><span class="section-icon">🎯</span> Classificações de Benefícios</h4>
                <span class="section-count">({len(config.benefit_classifications)})</span>
            </div>
            <div class="section-content">
                <div class="benefits-list">
                    {benefits_html}
                </div>
            </div>
        </div>
        """

    def _generate_dynamic_status_section(self, config: ClaimConfigDB) -> str:
        """Generate dynamic status by stage section with markdown processing."""
        if not config.dynamic_status_by_stage:
            return """
            <div class="config-section">
                <div class="section-header">
                    <h4><span class="section-icon">🔄</span> Status Dinâmico por Etapa</h4>
                </div>
                <div class="section-content">
                    <div class="empty-state">
                        <span class="empty-icon">🔄</span>
                        <span class="empty-text">Nenhum status dinâmico configurado</span>
                    </div>
                </div>
            </div>
            """

        status_html = ""
        for stage, status_info in config.dynamic_status_by_stage.items():
            # Process markdown content
            formatted_content = self._process_markdown_content(status_info.content)

            status_html += f"""
            <div class="status-item">
                <div class="status-header">
                    <span class="status-stage">{stage}</span>
                    <span class="status-order">#{status_info.order}</span>
                </div>
                <div class="status-content">
                    {formatted_content}
                </div>
            </div>
            """

        return f"""
        <div class="config-section">
            <div class="section-header">
                <h4><span class="section-icon">🔄</span> Status Dinâmico por Etapa</h4>
                <span class="section-count">({len(config.dynamic_status_by_stage)})</span>
            </div>
            <div class="section-content">
                <div class="status-list">
                    {status_html}
                </div>
            </div>
        </div>
        """

    def _generate_classifications_section(self, config: ClaimConfigDB) -> str:
        """Generate AI classifications section with improved visualization."""
        # Check if any classifications exist
        has_classifications = any([config.conversation_analysis, config.legal_context_classification, config.applicant_persona_classification])

        if not has_classifications:
            return """
            <div class="config-section">
                <div class="section-header">
                    <h4><span class="section-icon">🧠</span> Classificações IA</h4>
                </div>
                <div class="section-content">
                    <div class="empty-state">
                        <span class="empty-icon">🧠</span>
                        <span class="empty-text">Nenhuma classificação IA disponível</span>
                    </div>
                </div>
            </div>
            """

        classifications_html = ""

        if config.conversation_analysis:
            classifications_html += self._format_conversation_analysis(config.conversation_analysis)

        if config.legal_context_classification:
            classifications_html += self._format_legal_context(config.legal_context_classification)

        if config.applicant_persona_classification:
            classifications_html += self._format_applicant_persona(config.applicant_persona_classification)

        return f"""
        <div class="config-section">
            <div class="section-header">
                <h4><span class="section-icon">🧠</span> Classificações IA</h4>
            </div>
            <div class="section-content">
                <div class="classifications-list">
                    {classifications_html}
                </div>
            </div>
        </div>
        """

    def _format_conversation_analysis(self, analysis) -> str:
        """Format conversation analysis data with structured display."""
        # Extract data safely
        data = analysis.model_dump() if hasattr(analysis, "model_dump") else analysis if isinstance(analysis, dict) else {}

        # Get main metrics
        quality = data.get("conversation_quality", "N/A")
        engagement = data.get("engagement_level", "N/A")
        context_analysis = data.get("context_analysis", "")
        engagement_indicators = data.get("engagement_indicators", [])
        conversation_insights = data.get("conversation_insights", [])

        # Format quality badge
        quality_badge_class = {"hot": "quality-hot", "warm": "quality-warm", "cold": "quality-cold"}.get(quality, "quality-default")

        # Format engagement badge
        engagement_badge_class = {
            "muito_engajado": "engagement-high",
            "bem_engajado": "engagement-good",
            "moderadamente_engajado": "engagement-moderate",
            "pouco_engajado": "engagement-low",
            "desengajado": "engagement-none",
        }.get(engagement, "engagement-default")

        # Format engagement indicators
        indicators_html = ""
        if engagement_indicators:
            indicators_items = "\n".join([f'<li class="indicator-item">{indicator}</li>' for indicator in engagement_indicators[:4]])
            indicators_html = f"""
            <div class="metric-section">
                <h6 class="metric-title">Indicadores de Engajamento</h6>
                <ul class="indicators-list">
                    {indicators_items}
                    {f'<li class="indicator-more">... e mais {len(engagement_indicators) - 4} indicadores</li>' if len(engagement_indicators) > 4 else ''}
                </ul>
            </div>
            """

        # Format conversation insights
        insights_html = ""
        if conversation_insights:
            insights_items = "\n".join([f'<li class="insight-item">{insight}</li>' for insight in conversation_insights[:3]])
            insights_html = f"""
            <div class="metric-section">
                <h6 class="metric-title">Insights da Conversa</h6>
                <ul class="insights-list">
                    {insights_items}
                    {f'<li class="insight-more">... e mais {len(conversation_insights) - 3} insights</li>' if len(conversation_insights) > 3 else ''}
                </ul>
            </div>
            """

        return f"""
        <div class="classification-item">
            <div class="classification-header">
                <span class="classification-icon">💬</span>
                <span class="classification-title">Análise de Conversa</span>
            </div>
            <div class="classification-details">
                <div class="metrics-grid">
                    <div class="metric-card">
                        <div class="metric-label">Qualidade</div>
                        <div class="metric-value">
                            <span class="metric-badge {quality_badge_class}">{quality.upper()}</span>
                        </div>
                    </div>
                    <div class="metric-card">
                        <div class="metric-label">Engajamento</div>
                        <div class="metric-value">
                            <span class="metric-badge {engagement_badge_class}">{engagement.replace('_', ' ').title()}</span>
                        </div>
                    </div>
                </div>
                {f'<div class="context-analysis-section"><h6 class="metric-title">Análise Contextual</h6><p class="context-text">{context_analysis}</p></div>' if context_analysis else ''}
                {indicators_html}
                {insights_html}
            </div>
        </div>
        """

    def _format_legal_context(self, classification) -> str:
        """Format legal context classification with structured display."""
        # Extract data safely
        data = classification.model_dump() if hasattr(classification, "model_dump") else classification if isinstance(classification, dict) else {}

        # Get all dimensions
        legal_experience = data.get("legal_experience", "N/A")
        urgency_level = data.get("urgency_level", "N/A")
        confidence_level = data.get("confidence_level", "N/A")
        process_readiness = data.get("process_readiness", "N/A")
        expectation_level = data.get("expectation_level", "N/A")
        reasoning = data.get("reasoning", "")

        # Format dimensions in a grid
        dimensions_html = f"""
        <div class="legal-dimensions-grid">
            <div class="dimension-card">
                <div class="dimension-label">Experiência Legal</div>
                <div class="dimension-value experience-{legal_experience}">{legal_experience.title()}</div>
            </div>
            <div class="dimension-card">
                <div class="dimension-label">Urgência</div>
                <div class="dimension-value urgency-{urgency_level}">{urgency_level.title()}</div>
            </div>
            <div class="dimension-card">
                <div class="dimension-label">Confiança</div>
                <div class="dimension-value confidence-{confidence_level}">{confidence_level.title()}</div>
            </div>
            <div class="dimension-card">
                <div class="dimension-label">Preparação</div>
                <div class="dimension-value readiness-{process_readiness}">{process_readiness.title()}</div>
            </div>
            <div class="dimension-card">
                <div class="dimension-label">Expectativa</div>
                <div class="dimension-value expectation-{expectation_level}">{expectation_level.title()}</div>
            </div>
        </div>
        """

        return f"""
        <div class="classification-item">
            <div class="classification-header">
                <span class="classification-icon">⚖️</span>
                <span class="classification-title">Contexto Legal</span>
            </div>
            <div class="classification-details">
                {dimensions_html}
                {f'<div class="reasoning-section"><h6 class="metric-title">Análise</h6><p class="reasoning-text">{reasoning}</p></div>' if reasoning else ''}
            </div>
        </div>
        """

    def _format_applicant_persona(self, classification) -> str:
        """Format applicant persona classification with structured display."""
        # Extract data safely
        data = classification.model_dump() if hasattr(classification, "model_dump") else classification if isinstance(classification, dict) else {}

        # Get all dimensions
        age_profile = data.get("age_profile", "N/A")
        education_level = data.get("education_level", "N/A")
        technology_comfort = data.get("technology_comfort", "N/A")
        representative_status = data.get("representative_status", "N/A")
        socioeconomic_context = data.get("socioeconomic_context", "N/A")
        reasoning = data.get("reasoning", "")

        # Map values to user-friendly labels
        age_labels = {"young_adult": "👤 Jovem Adulto (18-35)", "middle_aged": "👨‍💼 Meia Idade (36-60)", "senior": "👴 Idoso (60+)"}

        education_labels = {"basic": "📚 Básico", "intermediate": "🎓 Intermediário", "advanced": "🎯 Avançado"}

        tech_labels = {"natural": "💻 Natural", "functional": "📱 Funcional", "struggling": "⚡ Com Dificuldade"}

        rep_labels = {
            "self_applicant": "🙋 Próprio Requerente",
            "family_helper": "👨‍👩‍👧‍👦 Ajuda Familiar",
            "caregiver": "🤝 Cuidador",
            "professional_rep": "👔 Representante Profissional",
        }

        socio_labels = {"low_income": "💰 Baixa Renda", "middle_class": "🏠 Classe Média", "upper_middle": "🏢 Classe Média Alta"}

        # Format persona cards
        persona_cards_html = f"""
        <div class="persona-dimensions-grid">
            <div class="persona-card">
                <div class="persona-dimension-title">Faixa Etária</div>
                <div class="persona-dimension-value age-{age_profile}">{age_labels.get(age_profile, age_profile.title())}</div>
            </div>
            <div class="persona-card">
                <div class="persona-dimension-title">Educação</div>
                <div class="persona-dimension-value education-{education_level}">{education_labels.get(education_level, education_level.title())}</div>
            </div>
            <div class="persona-card">
                <div class="persona-dimension-title">Tecnologia</div>
                <div class="persona-dimension-value tech-{technology_comfort}">{tech_labels.get(technology_comfort, technology_comfort.title())}</div>
            </div>
            <div class="persona-card">
                <div class="persona-dimension-title">Representação</div>
                <div class="persona-dimension-value rep-{representative_status}">{rep_labels.get(representative_status, representative_status.replace('_', ' ').title())}</div>
            </div>
            <div class="persona-card">
                <div class="persona-dimension-title">Contexto Socioeconômico</div>
                <div class="persona-dimension-value socio-{socioeconomic_context}">{socio_labels.get(socioeconomic_context, socioeconomic_context.replace('_', ' ').title())}</div>
            </div>
        </div>
        """

        return f"""
        <div class="classification-item">
            <div class="classification-header">
                <span class="classification-icon">👤</span>
                <span class="classification-title">Persona do Requerente</span>
            </div>
            <div class="classification-details">
                {persona_cards_html}
                {f'<div class="reasoning-section"><h6 class="metric-title">Análise</h6><p class="reasoning-text">{reasoning}</p></div>' if reasoning else ''}
            </div>
        </div>
        """

    def _process_markdown_content(self, content: str) -> str:
        """Process markdown content and convert to HTML for better display."""
        if not content:
            return ""

        # Start with the original content
        html_content = content

        # Convert markdown headers
        html_content = re.sub(r"^# (.*?)$", r'<h3 class="status-h3">\1</h3>', html_content, flags=re.MULTILINE)
        html_content = re.sub(r"^## (.*?)$", r'<h4 class="status-h4">\1</h4>', html_content, flags=re.MULTILINE)
        html_content = re.sub(r"^### (.*?)$", r'<h5 class="status-h5">\1</h5>', html_content, flags=re.MULTILINE)

        # Convert bold text
        html_content = re.sub(r"\*\*(.*?)\*\*", r'<strong class="status-bold">\1</strong>', html_content)

        # Convert italic text
        html_content = re.sub(r"\*(.*?)\*", r'<em class="status-italic">\1</em>', html_content)

        # Convert code inline
        html_content = re.sub(r"`(.*?)`", r'<code class="status-code">\1</code>', html_content)

        # Convert status badges like ✅ (DONE), ✅ (APPROVED), etc.
        html_content = re.sub(r"✅\s*\(DONE\)", r'<span class="status-badge status-done">✅ DONE</span>', html_content)
        html_content = re.sub(r"✅\s*\(APPROVED\)", r'<span class="status-badge status-approved">✅ APPROVED</span>', html_content)
        html_content = re.sub(r"❌\s*\(([^)]+)\)", r'<span class="status-badge status-error">❌ \1</span>', html_content)
        html_content = re.sub(r"⏳\s*\(([^)]+)\)", r'<span class="status-badge status-pending">⏳ \1</span>', html_content)

        # Process lines and handle nested structure
        lines = html_content.split("\n")
        processed_lines = []

        for line in lines:
            original_line = line
            stripped_line = line.strip()

            if not stripped_line:
                processed_lines.append('<br class="status-break">')
                continue

            # Calculate indentation level by counting leading spaces/tabs
            leading_spaces = len(original_line) - len(original_line.lstrip())
            indent_level = min(leading_spaces // 2, 3)  # Max 3 levels, normalize every 2 spaces = 1 level

            # Handle bullet points and numbered lists
            if stripped_line.startswith("- ") or stripped_line.startswith("* "):
                list_content = stripped_line[2:].strip()
                processed_lines.append(f'<div class="status-list-item status-indent-{indent_level}">• {list_content}</div>')

            elif re.match(r"^\d+\.\s", stripped_line):
                list_content = re.sub(r"^\d+\.\s", "", stripped_line)
                # Extract the number
                match = re.match(r"^(\d+)\.\s", stripped_line)
                number = match.group(1) if match else "1"
                processed_lines.append(
                    f'<div class="status-list-item status-indent-{indent_level}"><span class="status-number">{number}.</span> {list_content}</div>'
                )

            # Handle lines that start with arrows (continuation/sub-items)
            elif stripped_line.startswith("->") or stripped_line.startswith("-&gt;"):
                arrow_content = re.sub(r"^-&?gt;\s*", "", stripped_line).strip()
                processed_lines.append(f'<div class="status-continuation status-indent-{indent_level + 1}">→ {arrow_content}</div>')

            else:
                # Regular paragraph
                if indent_level > 0:
                    processed_lines.append(f'<div class="status-paragraph status-indent-{indent_level}">{stripped_line}</div>')
                else:
                    processed_lines.append(f'<p class="status-paragraph">{stripped_line}</p>')

        return "\n".join(processed_lines)

    def get_enhanced_css(self) -> str:
        """Get enhanced CSS styles for claim config tab."""
        return """
        /* Claim Config Enhanced Styles */
        .claim-config-content {
            padding: 0;
        }

        .config-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 25px;
            padding-bottom: 15px;
            border-bottom: 2px solid #e1e8ed;
        }

        .config-header h3 {
            margin: 0;
            color: #2c3e50;
            display: flex;
            align-items: center;
            gap: 10px;
        }

        .config-icon {
            font-size: 1.2em;
        }

        .config-summary {
            display: flex;
            gap: 10px;
        }

        .summary-badge {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 6px 12px;
            border-radius: 20px;
            font-size: 12px;
            font-weight: 600;
            text-shadow: 0 1px 2px rgba(0,0,0,0.1);
        }

        .summary-badge.audio-enabled {
            background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
        }

        .summary-badge.audio-disabled {
            background: linear-gradient(135deg, #ffecd2 0%, #fcb69f 100%);
            color: #333;
        }

        .config-sections {
            display: flex;
            flex-direction: column;
            gap: 20px;
        }

        .config-section {
            background: #ffffff;
            border: 1px solid #e1e8ed;
            border-radius: 12px;
            padding: 20px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.04);
            transition: all 0.3s ease;
        }

        .config-section:hover {
            box-shadow: 0 4px 12px rgba(0,0,0,0.08);
            transform: translateY(-1px);
        }

        .section-header {
            display: flex;
            align-items: center;
            gap: 10px;
            margin-bottom: 15px;
            padding-bottom: 10px;
            border-bottom: 1px solid #f1f3f4;
        }

        .section-header h4 {
            margin: 0;
            color: #34495e;
            display: flex;
            align-items: center;
            gap: 8px;
            flex: 1;
        }

        .section-icon {
            font-size: 1.1em;
        }

        .section-count {
            background: #3498db;
            color: white;
            padding: 2px 8px;
            border-radius: 12px;
            font-size: 11px;
            font-weight: 600;
        }

        .section-content {
            color: #444;
        }

        /* Info Grid Styles */
        .info-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
            gap: 15px;
        }

        .info-item {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 12px;
            background: #f8f9fa;
            border-radius: 8px;
            border-left: 4px solid #3498db;
        }

        .info-label {
            font-weight: 600;
            color: #666;
            font-size: 13px;
        }

        .info-value {
            font-weight: 500;
            color: #2c3e50;
            font-size: 13px;
        }

        .info-value.claim-id {
            font-family: monospace;
            background: #e8f4fd;
            padding: 3px 6px;
            border-radius: 4px;
            color: #1e3a8a;
        }

        .info-value.agent-name {
            background: #f0f9ff;
            padding: 3px 8px;
            border-radius: 4px;
            color: #1e40af;
        }

        /* Persona Card Styles */
        .persona-card {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            border-radius: 12px;
            text-align: center;
        }

        .persona-name {
            font-size: 16px;
            font-weight: 600;
            margin-bottom: 5px;
        }

        .persona-id {
            font-size: 12px;
            opacity: 0.8;
            font-family: monospace;
        }

        /* Audio Settings Styles */
        .audio-settings {
            display: flex;
            flex-direction: column;
            gap: 15px;
        }

        .preference-toggle {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 15px;
            background: #f8f9fa;
            border-radius: 10px;
            border-left: 4px solid #3498db;
        }

        .toggle-label {
            font-weight: 600;
            color: #666;
        }

        .toggle-value {
            padding: 6px 12px;
            border-radius: 20px;
            font-size: 12px;
            font-weight: 600;
        }

        .toggle-value.enabled {
            background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
            color: white;
        }

        .toggle-value.disabled {
            background: linear-gradient(135deg, #ffecd2 0%, #fcb69f 100%);
            color: #333;
        }

        .audio-details {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 10px;
            padding-top: 10px;
        }

        .audio-item {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 8px 12px;
            background: #f1f3f4;
            border-radius: 6px;
        }

        .audio-label {
            font-size: 12px;
            color: #666;
            font-weight: 500;
        }

        .audio-value {
            font-size: 12px;
            color: #2c3e50;
            font-weight: 600;
        }

        /* Benefits List Styles */
        .benefits-list {
            display: flex;
            flex-direction: column;
            gap: 10px;
        }

        .benefit-item {
            padding: 12px;
            background: #f8f9fa;
            border-radius: 8px;
            border-left: 4px solid #27ae60;
        }

        .benefit-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .benefit-type {
            font-weight: 600;
            color: #2c3e50;
        }

        .benefit-confidence {
            background: #27ae60;
            color: white;
            padding: 2px 8px;
            border-radius: 12px;
            font-size: 11px;
            font-weight: 600;
        }

        /* Status List Styles */
        .status-list {
            display: flex;
            flex-direction: column;
            gap: 12px;
        }

        .status-item {
            background: #f8f9fa;
            border-radius: 12px;
            border-left: 4px solid #9b59b6;
            border: 1px solid #e1e8ed;
            box-shadow: 0 2px 4px rgba(0,0,0,0.04);
            transition: all 0.3s ease;
            overflow: hidden;
        }

        .status-item:hover {
            box-shadow: 0 4px 12px rgba(0,0,0,0.08);
            transform: translateY(-1px);
        }

        .status-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 15px 20px 12px 20px;
            background: #ffffff;
            border-bottom: 1px solid #e9ecef;
            margin: 0;
        }

        .status-stage {
            font-weight: 700;
            color: #2c3e50;
            font-size: 15px;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }

        .status-order {
            background: linear-gradient(135deg, #9b59b6 0%, #8e44ad 100%);
            color: white;
            padding: 6px 12px;
            border-radius: 16px;
            font-size: 12px;
            font-weight: 700;
            text-shadow: 0 1px 2px rgba(0,0,0,0.1);
            box-shadow: 0 2px 4px rgba(155, 89, 182, 0.3);
        }

        .status-content {
            color: #444;
            font-size: 14px;
            line-height: 1.6;
            background: #ffffff;
            padding: 20px;
            margin: 0;
        }

        /* Status Content Typography */
        .status-content .status-h3 {
            color: #2c3e50;
            font-size: 16px;
            font-weight: 700;
            margin: 0 0 12px 0;
            padding-bottom: 8px;
            border-bottom: 2px solid #9b59b6;
        }

        .status-content .status-h4 {
            color: #34495e;
            font-size: 15px;
            font-weight: 600;
            margin: 15px 0 10px 0;
        }

        .status-content .status-h5 {
            color: #5a6c7d;
            font-size: 14px;
            font-weight: 600;
            margin: 12px 0 8px 0;
        }

        .status-content .status-paragraph {
            margin: 8px 0;
            color: #555;
            line-height: 1.6;
        }

        .status-content .status-bold {
            font-weight: 700;
            color: #2c3e50;
        }

        .status-content .status-italic {
            font-style: italic;
            color: #6c757d;
        }

        .status-content .status-code {
            background: #f8f9fa;
            padding: 2px 6px;
            border-radius: 4px;
            font-family: 'Courier New', monospace;
            font-size: 13px;
            color: #e83e8c;
            border: 1px solid #e9ecef;
        }

        /* Controlled Indentation System */
        .status-content .status-indent-0 {
            margin-left: 0;
        }

        .status-content .status-indent-1 {
            margin-left: 20px;
        }

        .status-content .status-indent-2 {
            margin-left: 40px;
        }

        .status-content .status-indent-3 {
            margin-left: 60px;
        }

        .status-content .status-list-item {
            margin: 8px 0;
            padding: 6px 12px;
            color: #555;
            line-height: 1.5;
            background: #f8f9fa;
            border-radius: 6px;
            border-left: 3px solid #9b59b6;
            display: flex;
            align-items: flex-start;
            gap: 8px;
        }

        .status-content .status-number {
            color: #9b59b6;
            font-weight: 700;
            min-width: 20px;
            flex-shrink: 0;
        }

        .status-content .status-continuation {
            margin: 6px 0;
            padding: 8px 12px;
            color: #666;
            line-height: 1.5;
            background: #f1f3f4;
            border-radius: 6px;
            border-left: 3px solid #6c757d;
            font-style: italic;
        }

        .status-content .status-break {
            margin: 8px 0;
            height: 4px;
        }

        /* Status Badges */
        .status-content .status-badge {
            display: inline-block;
            padding: 4px 8px;
            border-radius: 12px;
            font-size: 11px;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            margin: 0 4px;
            border: 1px solid transparent;
        }

        .status-content .status-done {
            background: linear-gradient(135deg, #27ae60 0%, #2ecc71 100%);
            color: white;
            border-color: #27ae60;
            box-shadow: 0 2px 4px rgba(39, 174, 96, 0.3);
        }

        .status-content .status-approved {
            background: linear-gradient(135deg, #3498db 0%, #5dade2 100%);
            color: white;
            border-color: #3498db;
            box-shadow: 0 2px 4px rgba(52, 152, 219, 0.3);
        }

        .status-content .status-error {
            background: linear-gradient(135deg, #e74c3c 0%, #ec7063 100%);
            color: white;
            border-color: #e74c3c;
            box-shadow: 0 2px 4px rgba(231, 76, 60, 0.3);
        }

        .status-content .status-pending {
            background: linear-gradient(135deg, #f39c12 0%, #f7dc6f 100%);
            color: white;
            border-color: #f39c12;
            box-shadow: 0 2px 4px rgba(243, 156, 18, 0.3);
        }

        /* Classifications Styles */
        .classifications-list {
            display: flex;
            flex-direction: column;
            gap: 15px;
        }

        .classification-item {
            border: 1px solid #e1e8ed;
            border-radius: 8px;
            overflow: hidden;
        }

        .classification-header {
            background: #f8f9fa;
            padding: 12px 15px;
            display: flex;
            align-items: center;
            gap: 10px;
            border-bottom: 1px solid #e1e8ed;
        }

        .classification-icon {
            font-size: 14px;
        }

        .classification-title {
            font-weight: 600;
            color: #2c3e50;
        }

        .classification-details {
            padding: 15px;
        }

        .classification-data {
            background: #f8f9fa;
            padding: 12px;
            border-radius: 6px;
            font-size: 12px;
            line-height: 1.4;
            color: #444;
            margin: 0;
            white-space: pre-wrap;
            overflow-x: auto;
        }

        /* Empty State Styles */
        .empty-state {
            text-align: center;
            padding: 30px 20px;
            color: #999;
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 10px;
        }

        .empty-icon {
            font-size: 2em;
            opacity: 0.5;
        }

        .empty-text {
            font-style: italic;
        }

        /* Metrics Grid Styles */
        .metrics-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 10px;
            margin-bottom: 15px;
        }

        .metric-card {
            background: #f8f9fa;
            border: 1px solid #e1e8ed;
            border-radius: 8px;
            padding: 10px 15px;
            text-align: center;
        }

        .metric-label {
            font-size: 11px;
            color: #666;
            margin-bottom: 5px;
        }

        .metric-value {
            font-size: 18px;
            font-weight: 700;
            color: #2c3e50;
        }

        .metric-badge {
            display: inline-block;
            padding: 4px 10px;
            border-radius: 15px;
            font-size: 11px;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }

        .quality-hot { background: linear-gradient(135deg, #ff6b6b 0%, #ff4757 100%); }
        .quality-warm { background: linear-gradient(135deg, #ff9f43 0%, #ee5253 100%); }
        .quality-cold { background: linear-gradient(135deg, #4834d4 0%, #3498db 100%); }
        .quality-default { background: linear-gradient(135deg, #bdc3c7 0%, #95a5a6 100%); }

        .engagement-high { background: linear-gradient(135deg, #27ae60 0%, #2ecc71 100%); }
        .engagement-good { background: linear-gradient(135deg, #2ecc71 0%, #27ae60 100%); }
        .engagement-moderate { background: linear-gradient(135deg, #f39c12 0%, #f7dc6f 100%); }
        .engagement-low { background: linear-gradient(135deg, #e74c3c 0%, #ec7063 100%); }
        .engagement-none { background: linear-gradient(135deg, #95a5a6 0%, #7f8c8d 100%); }

        /* Context Analysis Section Styles */
        .context-analysis-section .context-text {
            color: #555;
            font-size: 14px;
            line-height: 1.6;
            margin-top: 10px;
            padding-left: 20px;
            border-left: 4px solid #9b59b6;
        }

        /* Legal Dimensions Grid Styles */
        .legal-dimensions-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
            gap: 10px;
            margin-top: 15px;
        }

        .dimension-card {
            background: #f8f9fa;
            border: 1px solid #e1e8ed;
            border-radius: 8px;
            padding: 10px 15px;
            text-align: center;
        }

        .dimension-label {
            font-size: 11px;
            color: #666;
            margin-bottom: 5px;
        }

        .dimension-value {
            font-size: 16px;
            font-weight: 700;
            color: #2c3e50;
        }

        .experience-low { color: #e74c3c; }
        .experience-moderate { color: #f39c12; }
        .experience-high { color: #27ae60; }

        .urgency-low { color: #27ae60; }
        .urgency-moderate { color: #f39c12; }
        .urgency-high { color: #e74c3c; }

        .confidence-low { color: #e74c3c; }
        .confidence-moderate { color: #f39c12; }
        .confidence-high { color: #27ae60; }

        .readiness-low { color: #e74c3c; }
        .readiness-moderate { color: #f39c12; }
        .readiness-high { color: #27ae60; }

        .expectation-low { color: #e74c3c; }
        .expectation-moderate { color: #f39c12; }
        .expectation-high { color: #27ae60; }

        /* Persona Dimensions Grid Styles */
        .persona-dimensions-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
            gap: 10px;
            margin-top: 15px;
        }

        .persona-card {
            background: #f8f9fa;
            border: 1px solid #e1e8ed;
            border-radius: 8px;
            padding: 10px 15px;
            text-align: center;
        }

        .persona-dimension-title {
            font-size: 11px;
            color: #666;
            margin-bottom: 5px;
        }

        .persona-dimension-value {
            font-size: 16px;
            font-weight: 700;
            color: #2c3e50;
        }

        .age-young_adult { color: #3498db; }
        .age-middle_aged { color: #9b59b6; }
        .age-senior { color: #e74c3c; }

        .education-basic { color: #27ae60; }
        .education-intermediate { color: #f39c12; }
        .education-advanced { color: #e74c3c; }

        .tech-natural { color: #27ae60; }
        .tech-functional { color: #f39c12; }
        .tech-struggling { color: #e74c3c; }

        .rep-self_applicant { color: #27ae60; }
        .rep-family_helper { color: #f39c12; }
        .rep-caregiver { color: #e74c3c; }
        .rep-professional_rep { color: #3498db; }

        .socio-low_income { color: #e74c3c; }
        .socio-middle_class { color: #f39c12; }
        .socio-upper_middle { color: #27ae60; }

        /* Reasoning Section Styles */
        .reasoning-section .reasoning-text {
            color: #555;
            font-size: 14px;
            line-height: 1.6;
            margin-top: 10px;
            padding-left: 20px;
            border-left: 4px solid #9b59b6;
        }

        /* Metric Section Styles */
        .metric-section {
            margin-top: 15px;
        }

        .metric-title {
            font-size: 13px;
            font-weight: 600;
            color: #2c3e50;
            margin: 0 0 10px 0;
            padding-bottom: 5px;
            border-bottom: 1px solid #e1e8ed;
        }

        /* Indicators List Styles */
        .indicators-list {
            list-style: none;
            padding: 0;
            margin: 0;
        }

        .indicator-item {
            background: #f8f9fa;
            border: 1px solid #e1e8ed;
            border-radius: 6px;
            padding: 8px 12px;
            margin-bottom: 6px;
            color: #555;
            font-size: 13px;
            line-height: 1.4;
            display: flex;
            align-items: center;
            gap: 8px;
        }

        .indicator-item:before {
            content: "✓";
            color: #27ae60;
            font-weight: 700;
            min-width: 16px;
        }

        .indicator-more {
            background: #e9ecef;
            border: 1px solid #dee2e6;
            border-radius: 6px;
            padding: 6px 12px;
            margin-bottom: 6px;
            color: #6c757d;
            font-size: 12px;
            font-style: italic;
        }

        /* Insights List Styles */
        .insights-list {
            list-style: none;
            padding: 0;
            margin: 0;
        }

        .insight-item {
            background: #f1f3f4;
            border: 1px solid #e1e8ed;
            border-radius: 6px;
            padding: 8px 12px;
            margin-bottom: 6px;
            color: #555;
            font-size: 13px;
            line-height: 1.4;
            display: flex;
            align-items: center;
            gap: 8px;
        }

        .insight-item:before {
            content: "💡";
            min-width: 16px;
        }

        .insight-more {
            background: #e9ecef;
            border: 1px solid #dee2e6;
            border-radius: 6px;
            padding: 6px 12px;
            margin-bottom: 6px;
            color: #6c757d;
            font-size: 12px;
            font-style: italic;
        }

        /* Responsive Design */
        @media (max-width: 768px) {
            .config-header {
                flex-direction: column;
                align-items: flex-start;
                gap: 15px;
            }

            .info-grid {
                grid-template-columns: 1fr;
            }

            .audio-details {
                grid-template-columns: 1fr;
            }

            .preference-toggle {
                flex-direction: column;
                align-items: flex-start;
                gap: 10px;
            }

            .status-header {
                flex-direction: column;
                align-items: flex-start;
                gap: 10px;
                padding: 15px;
            }

            .status-stage {
                font-size: 14px;
            }

            /* Responsive indentation for mobile */
            .status-content .status-indent-1 {
                margin-left: 15px;
            }

            .status-content .status-indent-2 {
                margin-left: 25px;
            }

            .status-content .status-indent-3 {
                margin-left: 35px;
            }

            .status-content .status-list-item {
                padding: 8px 10px;
                flex-direction: column;
                gap: 4px;
            }

            .status-content .status-continuation {
                padding: 6px 10px;
            }
        }
        """
