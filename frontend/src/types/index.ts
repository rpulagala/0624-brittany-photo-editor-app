export type Role = "admin" | "stylist" | "front_desk" | "customer";

export type CustomerStatus =
  | "lead"
  | "consultation_scheduled"
  | "active_customer"
  | "maintenance_customer"
  | "inactive_customer";

export interface Customer {
  id: string;
  name: string;
  phone: string | null;
  email: string | null;
  address: string | null;
  date_of_birth: string | null;
  referral_source: string | null;
  consultation_date: string | null;
  hair_loss_stage: string | null;
  treatment_interest: string | null;
  status: CustomerStatus;
  notes: string | null;
  assigned_stylist_id: string | null;
  created_at: string;
  updated_at: string;
}

export type AppointmentType =
  | "consultation"
  | "wig_fitting"
  | "follow_up"
  | "maintenance_visit"
  | "hair_restoration_session";

export type AppointmentStatus = "scheduled" | "confirmed" | "completed" | "cancelled" | "no_show";

export interface Appointment {
  id: string;
  customer_id: string;
  stylist_id: string | null;
  type: AppointmentType;
  status: AppointmentStatus;
  scheduled_at: string;
  duration_minutes: number;
  created_at: string;
  updated_at: string;
}

export type PhotoCategory = "before" | "simulation" | "result";

export const PHOTO_SUBTYPES: Record<PhotoCategory, string[]> = {
  before: ["front", "left", "right", "top", "crown", "hairline_closeup"],
  simulation: ["conservative", "moderate", "premium"],
  result: ["month_1", "month_3", "month_6", "month_12", "follow_up"],
};

export interface Photo {
  id: string;
  customer_id: string;
  category: PhotoCategory;
  subtype: string;
  uploaded_by: string;
  upload_date: string;
  notes: string | null;
  view_url: string | null;
}

export type MessageChannel = "sms" | "email" | "whatsapp";

export interface MessageTemplate {
  id: string;
  name: string;
  channel: MessageChannel;
  subject: string | null;
  body: string;
  variables: Record<string, string>;
  created_at: string;
  updated_at: string;
}

export type MessageDirection = "outbound" | "inbound";
export type MessageStatus = "queued" | "sent" | "delivered" | "failed";

export interface Message {
  id: string;
  customer_id: string;
  channel: MessageChannel;
  template_id: string | null;
  direction: MessageDirection;
  status: MessageStatus;
  content: string;
  sent_by: string | null;
  created_at: string;
}

export interface CustomerMetrics {
  new_leads: number;
  conversions: number;
  active_customers: number;
  returning_customers: number;
}

export interface AppointmentMetrics {
  appointments_scheduled: number;
  appointments_completed: number;
  no_show_rate: number;
}

export interface DashboardMetrics {
  range_start: string;
  range_end: string;
  customers: CustomerMetrics;
  appointments: AppointmentMetrics;
}

export type TimelineEntry =
  | { entry_type: "photo"; occurred_at: string; photo: Photo }
  | { entry_type: "appointment"; occurred_at: string; appointment: Appointment };

export interface ProgressTimelineResponse {
  customer_id: string;
  entries: TimelineEntry[];
}

export type RiskReason = "overdue_appointment" | "no_recent_contact" | "stalled_lead";

export interface RiskFlag {
  reason: RiskReason;
  detail: string;
}

export interface AtRiskCustomer {
  customer_id: string;
  name: string;
  status: CustomerStatus;
  assigned_stylist_id: string | null;
  flags: RiskFlag[];
}

export interface RiskDetectionResponse {
  generated_at: string;
  customers: AtRiskCustomer[];
}

export interface ConsultationNote {
  id: string;
  customer_id: string;
  appointment_id: string | null;
  author_id: string;
  content: string;
  created_at: string;
}

export interface ProgressReport {
  id: string;
  customer_id: string;
  generated_by: string;
  created_at: string;
  download_url: string | null;
}
