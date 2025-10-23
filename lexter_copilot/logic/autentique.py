from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

from gql import Client, gql
from gql.transport.requests import RequestsHTTPTransport

from lexter_copilot.core.config import cfg


@dataclass
class DocumentInput:
    name: str
    refusable: bool = False
    sortable: bool = False


@dataclass
class SignerInput:
    name: str
    phone: Optional[str] = None
    email: Optional[str] = None
    action: str = "SIGN"  # SIGN or WITNESS
    delivery_method: str = "DELIVERY_METHOD_WHATSAPP"  # EMAIL or WHATSAPP
    positions: List[Dict[str, Any]] = field(
        default_factory=lambda: [
            {"element": "SIGNATURE", "x": "40.3", "y": "76.3", "z": 2},
            {"element": "SIGNATURE", "x": "39.9", "y": "77.9", "z": 4},
        ]
    )


danieleSigner = SignerInput(
    name="Daniele Carreira",
    email="daniele@carreiraadvogados.com.br",
    action="SIGN",
    delivery_method="DELIVERY_METHOD_EMAIL",
    positions=[
        {"element": "SIGNATURE", "x": "38.1", "y": "7.48", "z": 3},
        {"element": "SIGNATURE", "x": "39.0", "y": "55.8", "z": 5},
    ],
)


laraSigner = SignerInput(
    name="Lara Advogados",
    email="romulo.freire@lexter.ai",
    action="SIGN",
    delivery_method="DELIVERY_METHOD_EMAIL",
    # TODO: Add positions
)


class SignerName(str, Enum):
    LARA_ADVOGADOS = "Lara Advogados"
    DANIELE_CARREIRA = "Daniele Carreira"


partners_signers: Dict[SignerName, SignerInput] = {
    SignerName.LARA_ADVOGADOS: laraSigner,
    SignerName.DANIELE_CARREIRA: danieleSigner,
}


class AutentiqueClient:
    def __init__(self, api_token: str, dev_mode: bool = False):
        """
        Initialize Autentique client

        Args:
            api_token: Your Autentique API token
            dev_mode: If True, uses sandbox environment
        """
        self.api_token = api_token
        self.dev_mode = dev_mode

        base_url = "https://api.autentique.com.br/v2/graphql"
        transport = RequestsHTTPTransport(url=base_url, headers={"Authorization": f"Bearer {api_token}"})

        self.client = Client(transport=transport, fetch_schema_from_transport=True)

    def create_document(
        self,
        document: DocumentInput,
        signers: List[SignerInput],
        file_path: Path,
        organization_id: Optional[int] = None,
        folder_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Create a new document for digital signature

        Args:
            document: Document information
            signers: List of signers
            file_path: Path to the PDF file to be signed
            organization_id: Optional organization ID
            folder_id: Optional folder ID to store the document

        Returns:
            Dict containing the created document information
        """
        # Define the mutation
        mutation = gql(
            """
            mutation CreateDocumentMutation(
                $document: DocumentInput!,
                $signers: [SignerInput!]!,
                $file: Upload!,
                $dev_mode: Boolean!
            ) {
                createDocument(
                    sandbox: $dev_mode,
                    document: $document,
                    signers: $signers,
                    file: $file,
                ) {
                    id
                    name
                    refusable
                    sortable
                    created_at
                    signatures {
                        public_id
                        name
                        email
                        created_at
                        action { name }
                        link { short_link }
                        user { id name email }
                        positions { element x y z }
                    }
                }
            }
        """
        )

        # Prepare variables
        variables = {
            "document": {"name": document.name, "refusable": document.refusable, "sortable": document.sortable},
            "signers": [
                {
                    key: value
                    for key, value in {
                        "name": signer.name,
                        "phone": signer.phone,
                        "email": signer.email,
                        "action": signer.action,
                        "delivery_method": signer.delivery_method,
                        "positions": signer.positions,
                    }.items()
                    if value is not None and value != ""
                }
                for signer in signers
            ],
            "file": None,  # Will be replaced with actual file
            "dev_mode": True if self.dev_mode else False,
        }

        # Add optional parameters if provided
        if organization_id:
            variables["organization_id"] = organization_id
        if folder_id:
            variables["folder_id"] = folder_id

        # Open and prepare the file for upload
        with open(file_path, "rb") as f:
            variables["file"] = f

            # Execute the mutation
            result = self.client.execute(mutation, variable_values=variables, upload_files=True)

            return result["createDocument"]

    def get_document(self, document_id: str) -> Dict[str, Any]:
        """
        Get details of a document by its ID

        Args:
            document_id: ID of the document to retrieve

        Returns:
            Dict containing the document details
        """
        # Define the query
        query = gql(
            """
            query GetDocument($document_id: UUID!) {
                document(id: $document_id) {
                    id
                    name
                    refusable
                    sortable
                    created_at
                    files { original signed pades }
                    signatures {
                        public_id
                        name
                        email
                        created_at
                        action { name }
                        user { id name email phone }
                        user_data { name email phone }
                        signed { ...event }
                    }
                }
            }
            fragment event on Event {
                ip
                port
                reason
                created_at
                geolocation {
                    country
                    countryISO
                    state
                    stateISO
                    city
                    zipcode
                    latitude
                    longitude
                }
            }
        """
        )

        # Execute the query
        result = self.client.execute(query, variable_values={"document_id": document_id})

        return result["document"]


if __name__ == "__main__":
    # Example usage
    api_token = cfg.secrets.AUTENTIQUE_API_SECRET_KEY.get_secret_value()
    client = AutentiqueClient(api_token=api_token, dev_mode=True)

    # Create document input
    document = DocumentInput(name="test_contract.pdf", refusable=False, sortable=True)

    # Create signers
    signers = [
        SignerInput(name="Romulo Filho", phone="+5585987064905", action="SIGN"),
    ]

    # Create the document
    result = client.create_document(
        document=document,
        signers=signers,
        file_path=Path("/workspaces/lexter-copilot-api/lexter_copilot/agents/communication/whatsapp_internal/assets/documents/proxy.docx"),
        # Optional parameters:
        # organization_id=123,
        # folder_id="a1b2c3"
    )

    print(result)

    # Get document details
    document_details = client.get_document(document_id=result["id"])
    print(document_details)
