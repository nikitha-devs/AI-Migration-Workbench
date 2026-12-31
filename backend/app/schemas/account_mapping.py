from pydantic import BaseModel, Field, field_validator


class AccountMappingUpdate(BaseModel):
    source_account_code: str = Field(min_length=1, max_length=50)
    target_account_code: str = Field(min_length=1, max_length=50)

    @field_validator("source_account_code", "target_account_code")
    @classmethod
    def clean_account_code(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Account code cannot be empty.")
        return value


class AccountOption(BaseModel):
    account_code: str
    account_name: str | None


class AccountMappingItem(BaseModel):
    account_mapping_id: int | None
    source_account_code: str
    source_account_name: str | None
    target_account_code: str | None
    target_account_name: str | None
    status: str


class AccountMappingsResponse(BaseModel):
    run_id: int
    source_accounts: list[AccountMappingItem]
    target_accounts: list[AccountOption]
    mapped_count: int
    unmapped_count: int
    all_mapped: bool


class AIAccountSuggestion(BaseModel):
    source_account_code: str
    suggested_target_account_code: str | None
    confidence: float = Field(ge=0.0, le=1.0)
    reasoning: str = Field(min_length=1, max_length=600)


class AIAccountSuggestionList(BaseModel):
    suggestions: list[AIAccountSuggestion]


class AIAccountSuggestionsResponse(BaseModel):
    run_id: int
    model: str
    suggestions: list[dict]
    note: str = (
        "AI suggestions are unverified. Review every suggestion and save each "
        "mapping manually. Generating suggestions does not change saved mappings."
    )
