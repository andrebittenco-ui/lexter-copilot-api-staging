from typing import List, Optional

import boto3
from boto3.dynamodb.conditions import Key

from lexter_copilot.constants import GSI1, GSI1_PK, GSI1_SK, PK, SK
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.database import get_table
from lexter_copilot.crud import base
from lexter_copilot.schemas import ticket as ticket_schemas

s3 = boto3.client("s3")


def get_tickets(
    table,
    company_id: Optional[str] = None,
    applicant_phone_number: Optional[str] = None,
) -> List[ticket_schemas.TicketDB]:
    """Get all tickets, with optional filtering by company ID and applicant phone number."""
    params = {
        "IndexName": GSI1,
        "KeyConditionExpression": Key(GSI1_PK).eq("TICKET"),
    }

    if company_id:
        params["KeyConditionExpression"] = params["KeyConditionExpression"] & Key(GSI1_SK).begins_with(f"#{company_id}")
        if applicant_phone_number:
            params["KeyConditionExpression"] = Key(GSI1_PK).eq("TICKET") & Key(GSI1_SK).begins_with(f"#{company_id}#{applicant_phone_number}")

    tickets = base.query_all(table, params)
    logger.info(f"Retrieved {len(tickets)} tickets for company_id={company_id}, phone={applicant_phone_number}")

    return [ticket_schemas.TicketDB(**ticket) for ticket in tickets]


def get_ticket_history(
    table,
    ticket_id: str,
) -> List[ticket_schemas.TicketDB]:
    """Get all historical versions of a ticket in chronological order."""
    params = {
        "KeyConditionExpression": Key(PK).eq(f"TICKET#{ticket_id}") & Key(SK).begins_with("TICKET#"),
    }

    tickets = base.query_all(table, params)
    logger.info(f"Retrieved {len(tickets)} historical versions for ticket {ticket_id}")

    return [ticket_schemas.TicketDB(**ticket) for ticket in tickets]


def get_last_ticket_version(
    table,
    ticket_id: str,
) -> Optional[ticket_schemas.TicketDB]:
    """Get the most recent version of a ticket."""
    params = {
        "KeyConditionExpression": Key(PK).eq(f"TICKET#{ticket_id}") & Key(SK).begins_with("TICKET#"),
        "ScanIndexForward": False,  # Sort in descending order to get most recent first
        "Limit": 1,
    }

    result = table.query(**params)["Items"]
    if result:
        logger.info(f"Retrieved latest version for ticket {ticket_id}")
    else:
        logger.warning(f"No versions found for ticket {ticket_id}")

    return ticket_schemas.TicketDB(**result[0]) if result else None


def insert_ticket(table, ticket: ticket_schemas.TicketDB) -> None:
    """Insert a new ticket into DynamoDB."""
    try:
        ticket_dict = ticket.model_dump(include=ticket_schemas.TicketDB.model_fields.keys())
        ticket_ = ticket_schemas.TicketDB(**ticket_dict)
        base.insert_item(table, ticket_)
        logger.info(f"Successfully inserted new ticket {ticket.id}")
    except Exception as e:
        logger.error(f"Failed to insert ticket {ticket.id}: {str(e)}")
        raise


def delete_ticket(
    table,
    ticket_id: str,
) -> None:
    """Delete a ticket and all its historical versions."""
    try:
        # Get all versions of the ticket
        ticket_history = get_ticket_history(table, ticket_id)

        if not ticket_history:
            logger.warning(f"No ticket found with ID {ticket_id} to delete")
            return

        # Delete all versions of the ticket
        for ticket in ticket_history:
            table.delete_item(Key={PK: ticket.pk, SK: ticket.sk})
            logger.debug(f"Deleted ticket version from {ticket.created_at} for ticket {ticket_id}")

        logger.info(f"Successfully deleted ticket {ticket_id} with {len(ticket_history)} versions")

    except Exception as e:
        logger.error(f"Failed to delete ticket {ticket_id}: {str(e)}")
        raise


if __name__ == "__main__":
    table = get_table()

    # Display initial state
    tickets = get_tickets(table)
    print(f"Initial ticket count: {len(tickets)}")

    # Test all operations
    ticket_id = "9999"
    test_ticket = ticket_schemas.TicketDB.model_validate(
        {"ticket_id": ticket_id, "company_id": ticket_id, "applicant_phone_number": ticket_id, "metadata": {"name": "test"}}
    )

    insert_ticket(table, test_ticket)
    history = get_ticket_history(table, ticket_id)
    latest = get_last_ticket_version(table, ticket_id)
    print(f"Created ticket {ticket_id} with {len(history)} versions")
    print(f"Latest version from {latest.created_at}")

    delete_ticket(table, ticket_id)
    print("Test complete")
