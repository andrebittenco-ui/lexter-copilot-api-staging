from datetime import datetime

from pydantic import BaseModel


class Execution(BaseModel):
    Id: str
    Input: dict
    StartTime: datetime
    Name: str
    RoleArn: str


class StateMachine(BaseModel):
    Id: str
    Name: str


class State(BaseModel):
    Name: str
    EnteredTime: datetime
    RetryCount: int


class Context(BaseModel):
    Execution: Execution
    StateMachine: StateMachine
    State: State


class BaseLambdaPayload(BaseModel):
    Body: dict
    Context: Context

    @classmethod
    def create_dummy(cls, body: dict = None, execution_id: str = "test-execution-id") -> "BaseLambdaPayload":
        """Create a dummy BaseLambdaPayload for testing purposes.

        Args:
            body: The payload body. Defaults to empty dict.
            execution_id: The execution ID. Defaults to "test-execution-id".

        Returns:
            A BaseLambdaPayload instance with dummy values.
        """
        now = datetime.now()
        return cls(
            Body=body or {},
            Context=Context(
                Execution=Execution(
                    Id=f"arn:aws:states:us-east-1:123456789012:execution:test-state-machine:{execution_id}",
                    Input={},
                    StartTime=now,
                    Name=execution_id,
                    RoleArn="arn:aws:iam::123456789012:role/test-role",
                ),
                StateMachine=StateMachine(Id="arn:aws:states:us-east-1:123456789012:stateMachine:test-state-machine", Name="test-state-machine"),
                State=State(Name="TestState", EnteredTime=now, RetryCount=0),
            ),
        )


if __name__ == "__main__":
    payload = BaseLambdaPayload.create_dummy()
    print(payload)
