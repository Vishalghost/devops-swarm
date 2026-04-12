variable "name" {}
variable "project" {}
variable "region" { default = "us-central1" }
variable "runtime" { default = "python311" }
variable "entry_point" { default = "main" }
variable "source_bucket" {}
variable "source_object" {}

provider "google" {
  project = var.project
  region  = var.region
}

resource "google_cloudfunctions2_function" "this" {
  name     = var.name
  location = var.region
  build_config {
    runtime     = var.runtime
    entry_point = var.entry_point
    source {
      storage_source {
        bucket = var.source_bucket
        object = var.source_object
      }
    }
  }
  service_config {
    max_instance_count = 10
    available_memory   = "256M"
    timeout_seconds    = 60
  }
}

output "uri" { value = google_cloudfunctions2_function.this.service_config[0].uri }
