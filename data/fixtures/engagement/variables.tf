variable "region" {
  type    = string
  default = "eu-central-1"
}

variable "environment" {
  type = string
}

variable "db_password" {
  description = "Master password of the payments database"
  type        = string
  sensitive   = true
}

variable "reporting_db_conn" {
  description = "ADO.NET connection string of the reporting replica"
  type        = string
  sensitive   = true
}

variable "alert_email" {
  type = string
}

variable "vpc_cidr" {
  type = string
}
