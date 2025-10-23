import json
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from lexter_copilot.schemas import cases as case_schemas


def generate_executions_report_from_file(case_data_path: Path):
    """
    Generate execution report from a case_data.json file.

    Args:
        case_data_path: Path to the case_data.json file
    """
    # Load case data
    with open(case_data_path, "r") as f:
        case_data = json.loads(f.read())

    # Extract task executions
    task_executions = case_data.get("task_executions", {})

    # Convert task executions to TaskExecution objects
    task_executions = {exec_id: case_schemas.TaskExecution(**execution_data) for exec_id, execution_data in task_executions.items()}

    # Generate report using existing function
    generate_executions_report(task_executions, case_data_path.parent)


def generate_executions_report(task_executions: dict[str, case_schemas.TaskExecution], output_dir: Path):
    """
    Create visualization of execution timeline from task executions.

    Args:
        task_executions: Dictionary mapping execution IDs to TaskExecution objects
        output_dir: Directory to save output files
    """
    # Parse execution data
    exec_list = []
    for exec_id, execution in task_executions.items():
        parsed_data = parse_execution_data(exec_id, execution)
        if parsed_data:
            exec_list.append(parsed_data)

    # Generate markdown report
    markdown_path = output_dir / "task_executions_report.md"
    markdown = "# Task Executions Report\n\n"

    if not exec_list:
        markdown += "No completed task executions found."
        with open(markdown_path, "w") as f:
            f.write(markdown)
        return

    # Convert to DataFrame and sort
    df = pd.DataFrame(exec_list)
    df = df.sort_values("started_at", ascending=False)

    # Add executions table
    markdown += "## Executions Table\n\n"
    markdown += "| Task Name | Status | Started At | Completed At | Duration (s) | Matrix Info |\n"
    markdown += "|-----------|---------|------------|--------------|--------------|-------------|\n"

    # Add rows in chronological order (first executions on top)
    for _, row in df.sort_values("started_at").iterrows():
        started_at = row["started_at"].strftime("%Hh %Mm %Ss")
        completed_at = row["completed_at"].strftime("%Hh %Mm %Ss")
        markdown += (
            f"| {row['exec_name']} | {row['status']} | {started_at} | {completed_at} | {row['duration']:.1f} | {row.get('matrix_info', '-')} |\n"
        )

    # Create and add timeline visualization
    images_dir = output_dir / "images"
    images_dir.mkdir(exist_ok=True)
    timeline_path = images_dir / "task_executions_timeline.png"
    create_timeline_plot(df, timeline_path)

    markdown += "\n## Timeline Visualization\n\n"
    markdown += f"![Task Execution Timeline](images/{timeline_path.name})\n"

    # Save markdown report
    with open(markdown_path, "w") as f:
        f.write(markdown)


def parse_execution_data(exec_id: str, execution: case_schemas.TaskExecution) -> dict:
    """Parse a single execution entry into a standardized format."""
    if not execution.completed_at:  # Skip incomplete executions
        return None

    return {
        "exec_name": execution.exec_name,
        "started_at": pd.to_datetime(execution.started_at),
        "completed_at": pd.to_datetime(execution.completed_at),
        "duration": (pd.to_datetime(execution.completed_at) - pd.to_datetime(execution.started_at)).total_seconds(),
        "status": execution.status,
        "matrix_info": execution.iteration,
    }


def create_timeline_plot(df: pd.DataFrame, timeline_path: Path):
    """Create and save timeline visualization."""
    # Create figure with larger margins to avoid tight_layout warning
    _ = plt.figure(figsize=(15, len(df) * 0.4 + 2))  # Added extra height
    ax = plt.gca()

    # Calculate positions and times
    y_positions = range(len(df))
    start_times = df["started_at"]
    durations = df["duration"]
    start_nums = [(t - df["started_at"].min()).total_seconds() for t in start_times]

    # Create plot
    ax.barh(y_positions, durations, left=start_nums, height=0.3)
    ax.set_yticks(y_positions)
    ax.set_yticklabels([f"{task}" for task in df["exec_name"]])

    # Customize plot
    ax.set_xlabel("Time (seconds)")
    ax.set_title("Task Execution Timeline")
    ax.grid(True, axis="x", alpha=0.3)

    # Add margins to avoid tight_layout warning
    plt.subplots_adjust(left=0.2, right=0.9, top=0.9, bottom=0.15)

    # Save plot
    plt.savefig(timeline_path)
    plt.close()


if __name__ == "__main__":
    from lexter_copilot.core.settings import DATA_DIR

    case_file = DATA_DIR / "cases_db/processo_1014604_17_2022_8_26_0506_1731066700_b00ee4d74577496cac0e0d/case_data.json"
    generate_executions_report_from_file(case_file)
