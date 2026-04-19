from pydantic import BaseModel, Field


class ChangedFile(BaseModel):
    filename: str
    patch: str = ""
    status: str = "modified"
    additions: int = 0
    deletions: int = 0


class PRInfo(BaseModel):
    owner: str = ""
    repo: str = ""
    pr_number: int = 0
    title: str = ""
    description: str = ""
    diff_text: str = Field(description="Full unified diff")
    changed_files: list[ChangedFile] = Field(default_factory=list)
