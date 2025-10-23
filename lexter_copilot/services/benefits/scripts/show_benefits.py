"""
Script para gerar um relatório HTML com todos os benefícios cadastrados e abrir no navegador.
"""

import webbrowser
from pathlib import Path

from lexter_copilot.services.benefits.crud import load_all_benefits
from lexter_copilot.services.benefits.schemas import Benefit


def generate_html_report(benefits: dict[str, Benefit], output_path: Path):
    """
    Gera um relatório HTML com todos os benefícios.
    """
    html = [
        "<!DOCTYPE html>",
        "<html lang='pt-BR'>",
        "<head>",
        "<meta charset='UTF-8'>",
        "<title>Relatório de Benefícios</title>",
        "<style>",
        "body { font-family: Arial, sans-serif; margin: 2em; }",
        "table { border-collapse: collapse; width: 100%; }",
        "th, td { border: 1px solid #ccc; padding: 8px; text-align: left; }",
        "th { background: #f0f0f0; }",
        "</style>",
        "</head>",
        "<body>",
        "<h1>Relatório de Benefícios</h1>",
        f"<p>Total de benefícios: <strong>{len(benefits)}</strong></p>",
        "<table>",
        "<tr><th>ID</th><th>Nome</th><th>Categoria</th><th>Descrição</th><th>Primeira Etapa</th></tr>",
    ]
    for benefit in benefits.values():
        html.append(
            f"<tr>"
            f"<td><code>{benefit.id}</code></td>"
            f"<td><strong>{benefit.name}</strong></td>"
            f"<td><code>{benefit.category.value}</code></td>"
            f"<td>{benefit.description}</td>"
            f"<td><code>{benefit.first_benefit_stage_id}</code></td>"
            f"</tr>"
        )
    html.extend(["</table>", "</body>", "</html>"])
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(html))
    print(f"Relatório gerado em: {output_path}")
    webbrowser.open(f"file://{output_path.resolve()}")


if __name__ == "__main__":
    benefits = load_all_benefits()
    output_file = Path(__file__).parent.parent / "data" / "benefits_report.html"
    generate_html_report(benefits, output_file)
