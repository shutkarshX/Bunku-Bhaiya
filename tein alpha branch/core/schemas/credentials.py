from pydantic import BaseModel, SecretStr


class Credentials(BaseModel):
    """Student login credentials strictly adhering to docs/GLOSSARY.md."""

    username: str
    password: SecretStr
