from datetime import datetime

from pydantic import BaseModel


class CustomerMetrics(BaseModel):
    new_leads: int
    conversions: int
    active_customers: int
    returning_customers: int


class AppointmentMetrics(BaseModel):
    appointments_scheduled: int
    appointments_completed: int
    no_show_rate: float


class DashboardMetrics(BaseModel):
    range_start: datetime
    range_end: datetime
    customers: CustomerMetrics
    appointments: AppointmentMetrics
