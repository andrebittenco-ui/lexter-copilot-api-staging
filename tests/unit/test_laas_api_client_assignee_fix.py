from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.external_services.laas_core.schemas.claims import Assignee, Claim


class TestLaasApiClientAssigneeFix:
    """Test that the assignees field fix works correctly."""

    def test_create_claim_with_missing_assignees(self):
        """Test that a Claim can be created when the API response is missing the assignees field."""
        # Create a mock API client
        api_client = laas_client

        # Mock response dictionary missing assignees field
        response_dict = {
            "id": "test-claim-id",
            "partnerId": "test-partner-id",
            "stage": "SCREENING",
            "status": "ACTIVE",
            "requester": {"name": "Test User", "phone": "1234567890"},
            "createdAt": "2025-01-01T00:00:00.000Z",
        }

        # This should not raise a validation error
        claim = api_client._create_claim_with_last_message(response_dict)

        # Verify the claim was created successfully
        assert isinstance(claim, Claim)
        assert claim.id == "test-claim-id"
        assert claim.partner_id == "test-partner-id"

        # Verify assignees was set to empty list
        assert isinstance(claim.assignees, list)
        assert len(claim.assignees) == 0

    def test_create_claim_with_existing_assignees(self):
        """Test that a Claim can be created when the API response includes the assignees field."""
        # Create a mock API client
        api_client = laas_client

        # Mock response dictionary with assignees field
        response_dict = {
            "id": "test-claim-id",
            "partnerId": "test-partner-id",
            "stage": "SCREENING",
            "status": "ACTIVE",
            "requester": {"name": "Test User", "phone": "1234567890"},
            "assignees": [{"id": "test-assignee-id-1", "name": "Test Assignee 1"}, {"id": "test-assignee-id-2", "name": "Test Assignee 2"}],
            "createdAt": "2025-01-01T00:00:00.000Z",
        }

        # This should not raise a validation error
        claim = api_client._create_claim_with_last_message(response_dict)

        # Verify the claim was created successfully
        assert isinstance(claim, Claim)
        assert claim.id == "test-claim-id"
        assert claim.partner_id == "test-partner-id"

        # Verify assignees was preserved
        assert isinstance(claim.assignees, list)
        assert len(claim.assignees) == 2

        assert isinstance(claim.assignees[0], Assignee)
        assert claim.assignees[0].id == "test-assignee-id-1"
        assert claim.assignees[0].name == "Test Assignee 1"

        assert isinstance(claim.assignees[1], Assignee)
        assert claim.assignees[1].id == "test-assignee-id-2"
        assert claim.assignees[1].name == "Test Assignee 2"
