/**
 * Shared TypeScript API and domain contracts mirroring backend/src/vyaparsetu/schemas/.
 * Schema version must stay synchronized with backend SCHEMA_VERSION.
 */

export const SCHEMA_VERSION = "1.0.0" as const;

/** Signed integer amount in paise (1 INR = 100 paise). */
export type Paise = number;

/** ISO-8601 timestamp string with explicit timezone offset (never naive). */
export type IsoAwareDateTime = string;

/** ISO-8601 calendar date string (YYYY-MM-DD). */
export type IsoDate = string;

export type CurrencyCode = "INR";

export type Provenance =
  | "BOOKED"
  | "VERIFIED_COMMITMENT"
  | "MODEL_ESTIMATE"
  | "HYPOTHETICAL";

export type AvailabilityStatus = "VERIFIED" | "BOUNDED" | "UNAVAILABLE";

export type ErrorCode =
  | "CONSENT_REQUIRED"
  | "CONSENT_EXPIRED"
  | "CONSENT_REVOKED"
  | "SCOPE_VIOLATION"
  | "VALIDATION_FAILED"
  | "STALE_REVISION"
  | "IDEMPOTENCY_CONFLICT"
  | "AMBIGUITY_INCOMPLETE"
  | "INPUT_UNSUPPORTED"
  | "NOT_FOUND";

export interface ApiMeta {
  request_id: string;
  schema_version: string;
  is_synthetic: boolean;
  synthetic_label: string;
}

export interface ApiErrorDetail {
  code: ErrorCode;
  message: string;
  details: Record<string, unknown> | null;
}

export interface ErrorEnvelope {
  request_id: string;
  schema_version: string;
  error: ApiErrorDetail;
}

export interface UnknownValue {
  status: AvailabilityStatus;
  reason_code: string;
  explanation: string;
}

/* ---------- Consent & Audit ---------- */

export type ConsentPurpose =
  | "owner_health_assessment"
  | "cash_decision_analysis"
  | "lender_evidence_export";

export type ConsentDataType =
  | "bank_transactions"
  | "invoices"
  | "receipts"
  | "payables"
  | "inventory"
  | "commitments"
  | "gst_summaries"
  | "lender_export";

export type ConsentStatus = "ACTIVE" | "REVOKED" | "EXPIRED";

export interface ConsentCreateRequest {
  business_id: string;
  purpose: ConsentPurpose;
  data_types: ConsentDataType[];
  date_range_start: IsoDate;
  date_range_end: IsoDate;
  expires_at: IsoAwareDateTime;
  simulated?: boolean;
}

export interface ConsentGrant {
  id: string;
  business_id: string;
  purpose: ConsentPurpose;
  data_types: ConsentDataType[];
  date_range_start: IsoDate;
  date_range_end: IsoDate;
  created_at: IsoAwareDateTime;
  expires_at: IsoAwareDateTime;
  revoked_at: IsoAwareDateTime | null;
  status: ConsentStatus;
  simulated: boolean;
}

export interface ConsentResponse {
  meta: ApiMeta;
  consent: ConsentGrant;
}

export interface ConsentRevokeResponse {
  meta: ApiMeta;
  consent: ConsentGrant;
  invalidated_assessment_count: number;
}

/* ---------- Ledger & Revisions ---------- */

export type SettlementType =
  | "customer_invoice_payment"
  | "advance"
  | "unapplied"
  | "unknown";

export type BankDirection = "INFLOW" | "OUTFLOW";
export type IssueSeverity = "ERROR" | "WARNING" | "INFO";

export interface Invoice {
  id: string;
  business_id: string;
  buyer_token: string;
  issue_date: IsoDate;
  due_date: IsoDate;
  currency: CurrencyCode;
  gross_paise: Paise;
  net_paise: Paise;
  tax_paise: Paise;
  status_flags: string[];
}

export interface Receipt {
  id: string;
  business_id: string;
  effective_at: IsoAwareDateTime;
  recorded_at: IsoAwareDateTime;
  amount_paise: Paise;
  currency: CurrencyCode;
  cash_movement_id: string;
  settlement_type: SettlementType;
  source: string;
  observed_at: IsoAwareDateTime;
  available_at: IsoAwareDateTime;
}

export interface ReceiptApplication {
  id: string;
  receipt_id: string;
  invoice_id: string;
  amount_paise: Paise;
  verified: boolean;
  evidence_id: string | null;
  observed_at: IsoAwareDateTime;
  available_at: IsoAwareDateTime;
}

export interface BankTxn {
  id: string;
  account_token: string;
  ts: IsoAwareDateTime;
  posting_date: IsoDate;
  direction: BankDirection;
  amount_paise: Paise;
  booked: boolean;
  cash_movement_id: string;
  masked_ref: string;
  source_hash: string;
  is_internal_transfer: boolean;
}

export interface Evidence {
  id: string;
  kind: string;
  supports: string;
  observed_at: IsoAwareDateTime;
  available_at: IsoAwareDateTime;
  source_record_ids: string[];
}

export interface LedgerRevision {
  id: string;
  business_id: string;
  revision_no: number;
  created_at: IsoAwareDateTime;
  available_at: IsoAwareDateTime;
  source_hashes: Record<string, string>;
  parent_revision_id: string | null;
}

export interface ValidationIssue {
  issue_code: string;
  severity: IssueSeverity;
  source_file: string | null;
  row_index: number | null;
  record_id: string | null;
  message: string;
}

export interface ImportPreviewResponse {
  meta: ApiMeta;
  business_id: string;
  can_commit: boolean;
  row_counts: Record<string, number>;
  source_hashes: Record<string, string>;
  issues: ValidationIssue[];
}

export interface ImportCommitResponse {
  meta: ApiMeta;
  revision: LedgerRevision;
  row_counts: Record<string, number>;
  issues: ValidationIssue[];
}

export interface WorkspaceSummaryResponse {
  meta: ApiMeta;
  business_id: string;
  business_name: string;
  persona: string;
  cash_floor_paise: Paise;
  active_consent_id: string | null;
  latest_revision: LedgerRevision | null;
  record_counts: Record<string, number>;
}

/* ---------- Cash Engine & Decisions ---------- */

export type CashEventKind =
  | "OPENING_ADJUSTMENT"
  | "INVOICE_COLLECTION"
  | "REGULAR_RECEIPT"
  | "WAGES"
  | "RENT"
  | "EMI"
  | "SUPPLIER_PAYMENT"
  | "EXTENSION_FEE"
  | "LOAN_REPAYMENT"
  | "OTHER";

export interface CashEvent {
  id: string;
  at: IsoAwareDateTime;
  amount_paise: Paise;
  kind: CashEventKind;
  provenance: Provenance;
  source_record_ids: string[];
}

export interface CashPathPoint {
  event_id: string;
  at: IsoAwareDateTime;
  kind: CashEventKind;
  amount_paise: Paise;
  balance_after_paise: Paise;
  below_floor: boolean;
  provenance: Provenance;
  source_record_ids: string[];
}

export interface CashSimulationResult {
  opening_paise: Paise;
  cash_floor_paise: Paise;
  horizon_end: IsoAwareDateTime;
  path: CashPathPoint[];
  first_breach: CashPathPoint | null;
  min_balance_paise: Paise;
  ending_balance_paise: Paise;
  policy_version: string;
  input_version: string;
}

export type ActionVerdict =
  | "WORKS_IN_ALL"
  | "FAILS_IN_SOME"
  | "WITHHELD"
  | "INCOMPLETE";

export interface AllocationEntry {
  receipt_id: string;
  invoice_id: string | null;
  amount_paise: Paise;
  is_unapplied_or_advance: boolean;
}

export interface CandidateState {
  state_id: string;
  label: string;
  allocations: AllocationEntry[];
  open_residuals_paise: Record<string, Paise>;
  exclusion_evidence_ids: string[];
}

export interface InformationSet {
  info_set_id: string;
  guard_time: IsoAwareDateTime;
  state_ids: string[];
  visible_evidence_ids: string[];
  unavailable_evidence_ids: string[];
}

export interface StateActionCell {
  state_id: string;
  option_id: string;
  stress_label: string | null;
  passes_floor: boolean;
  simulation: CashSimulationResult;
}

export interface OptionEvaluation {
  option_id: string;
  label: string;
  verdict: ActionVerdict;
  worst_case_fee_paise: Paise | null;
  min_balance_across_states_paise: Paise | null;
  first_failure_state_id: string | null;
  first_failure_event: CashPathPoint | null;
  withheld_reason: string | null;
}

export interface DecisiveEvidenceInfo {
  evidence_id: string;
  description: string;
  expected_available_at: IsoAwareDateTime;
  guard_time: IsoAwareDateTime;
  available_before_guard: boolean;
}

export interface AmbiguityCapInfo {
  cap_name: string;
  cap_limit: number;
  observed_or_bound: number;
  next_step: string;
}

export interface AmbiguityScenarioOverride {
  cash_floor_paise?: Paise | null;
  extension_fee_paise?: Paise | null;
  delay_days?: number | null;
  extension_payment_date?: IsoDate | null;
}

export interface AmbiguityTestRequest {
  receipt_id: string;
  horizon_days?: number;
  include_default_stress?: boolean;
  scenario_override?: AmbiguityScenarioOverride | null;
}

export interface AmbiguityTestResponse {
  meta: ApiMeta;
  business_id: string;
  revision_id: string;
  receipt_id: string;
  status: ActionVerdict;
  is_hypothetical_override: boolean;
  states: CandidateState[];
  information_sets: InformationSet[];
  evaluations: OptionEvaluation[];
  cells: StateActionCell[];
  recommended_option_id: string | null;
  decisive_evidence: DecisiveEvidenceInfo[];
  cap_hit: AmbiguityCapInfo | null;
  policy_version: string;
}

/* ---------- Assessment & P0.5 Capabilities ---------- */

export type ConfidenceLevel = "HIGH" | "MEDIUM" | "LOW" | "NOT_ENOUGH_EVIDENCE";
export type HealthTileStatus = "AVAILABLE" | "UNKNOWN";
export type WarningLevel = "INFO" | "WATCH" | "ALERT" | "CRITICAL";
export type ActionUrgency = "IMMEDIATE" | "SOON" | "ROUTINE";
export type ReadinessItemStatus = "MET" | "NOT_MET" | "UNKNOWN";
export type ReadinessOverallStatus = "READY_ON_POLICY" | "NOT_YET" | "INDETERMINATE";
export type StressLevel = "NORMAL" | "WATCH" | "HIGH";

export interface EvidenceConfidenceCard {
  level: ConfidenceLevel;
  reasons: string[];
  factors: Array<{
    factor_id: string;
    label: string;
    status: string;
    detail: string;
  }>;
  policy_version: string;
}

export interface HealthTile {
  tile_id: string;
  label: string;
  status: HealthTileStatus;
  value_paise: Paise | null;
  value_display: string | null;
  trend: string | null;
  provenance: Provenance | null;
  unknown: UnknownValue | null;
  explanation: string;
  source_record_ids: string[];
  policy_version: string;
}

export interface Finding {
  id: string;
  rule_id: string;
  policy_version: string;
  severity: WarningLevel;
  title: string;
  explanation: string;
  inputs: Record<string, unknown>;
  source_record_ids: string[];
  amount_paise: Paise | null;
  event_date: IsoDate | null;
  provenance: Provenance;
}

export interface CashWarning {
  id: string;
  level: WarningLevel;
  rule_id: string;
  policy_version: string;
  title: string;
  explanation: string;
  trigger_event: CashPathPoint | null;
  provenance: Provenance;
}

export interface AssessmentLatestResponse {
  meta: ApiMeta;
  business_id: string;
  revision_id: string;
  assessed_at: IsoAwareDateTime;
  cash_flow_summary: {
    period_label: string;
    opening_paise: Paise;
    inflows_paise: Paise;
    outflows_paise: Paise;
    transfers_excluded_paise: Paise;
    closing_paise: Paise;
    source_record_ids: string[];
  };
  health_tiles: HealthTile[];
  evidence_confidence: EvidenceConfidenceCard;
  findings: Finding[];
  warnings: CashWarning[];
  policy_versions: Record<string, string>;
}

export interface RevenueForecastResponse {
  meta: ApiMeta;
  business_id: string;
  revision_id: string;
  method: string;
  history_weeks: number;
  horizon_weeks: number;
  history: Array<{
    week_start: IsoDate;
    point_paise: Paise;
    lower_80_paise: Paise | null;
    upper_80_paise: Paise | null;
    provenance: Provenance;
  }>;
  forecast: Array<{
    week_start: IsoDate;
    point_paise: Paise;
    lower_80_paise: Paise | null;
    upper_80_paise: Paise | null;
    provenance: Provenance;
  }>;
  assumptions: string[];
  limitations: string[];
  policy_version: string;
}

export interface WorkingCapitalResponse {
  meta: ApiMeta;
  business_id: string;
  revision_id: string;
  status: AvailabilityStatus;
  net_min_paise: Paise | null;
  net_max_paise: Paise | null;
  cannot_compute_reason: string | null;
  components: Array<{
    name: string;
    status: AvailabilityStatus;
    min_paise: Paise | null;
    max_paise: Paise | null;
    unavailable_reason: string | null;
    source_record_ids: string[];
  }>;
  policy_version: string;
}

export interface ReadinessResponse {
  meta: ApiMeta;
  business_id: string;
  revision_id: string;
  overall_status: ReadinessOverallStatus;
  items: Array<{
    item_id: string;
    label: string;
    status: ReadinessItemStatus;
    explanation: string;
    source_record_ids: string[];
  }>;
  disclaimer: string;
  policy_version: string;
}

export interface StressIndicatorsResponse {
  meta: ApiMeta;
  business_id: string;
  revision_id: string;
  indicators: Array<{
    indicator_id: string;
    label: string;
    level: StressLevel;
    observed_value: string;
    threshold_description: string;
    explanation: string;
    source_record_ids: string[];
  }>;
  disclaimer: string;
  policy_version: string;
}

export interface AffordabilityRequest {
  annual_rate_bps: number;
  tenor_months: number;
  max_principal_paise?: Paise;
  cash_floor_paise?: Paise | null;
}

export interface AffordabilityResponse {
  meta: ApiMeta;
  business_id: string;
  revision_id: string;
  verdict: ActionVerdict;
  provenance: Provenance;
  base_max_principal_paise: Paise | null;
  stress_max_principal_paise: Paise | null;
  first_failure_event: CashPathPoint | null;
  withheld_reason: string | null;
  assumptions: string[];
  disclaimer: string;
  policy_version: string;
}
