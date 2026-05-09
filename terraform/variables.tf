variable "environment"           { type = string }
variable "aws_region"            { type = string; default = "us-east-1" }
variable "oracle_schedule"       { type = string; default = "rate(5 minutes)" }
variable "chainlink_node_url"    { type = string }
variable "chainlink_job_id"      { type = string }
variable "chainlink_signing_key" { type = string; sensitive = true }
variable "openweathermap_api_key" { type = string; sensitive = true }
variable "flightaware_api_key"   { type = string; sensitive = true }
variable "agriapi_key"           { type = string; sensitive = true; default = "" }
variable "oracle_policy_params"  {
  type        = string
  default     = "[]"
  description = "JSON array of active policy fetch parameters for the aggregator"
}
