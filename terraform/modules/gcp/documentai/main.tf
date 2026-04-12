variable "name" {}
variable "project" {}
variable "region" { default = "us" }
variable "processor_type" { default = "OCR_PROCESSOR" }

provider "google" {
  project = var.project
  region  = var.region
}

resource "google_document_ai_processor" "this" {
  display_name = var.name
  location     = var.region
  type         = var.processor_type
}

output "processor_name" { value = google_document_ai_processor.this.name }
