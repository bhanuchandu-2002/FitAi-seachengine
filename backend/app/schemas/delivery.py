from pydantic import BaseModel, Field


class DeliveryCheckRequest(BaseModel):
    pincode: str = Field(min_length=6, max_length=6)
    order_total: float = Field(default=0, ge=0)


class DeliveryAreaOption(BaseModel):
    name: str
    branch_type: str
    block: str
    division: str
    district: str
    state: str


class DeliveryCheckResponse(BaseModel):
    pincode: str
    serviceable: bool
    locality: str
    block: str
    division: str
    district: str
    state: str
    city: str
    areas: list[DeliveryAreaOption]
    cod_available: bool
    express_available: bool
    standard_days_min: int
    standard_days_max: int
    express_days_min: int
    express_days_max: int
    shipping_fee: float
    free_shipping_threshold: float
    message: str
