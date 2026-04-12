variable "name" {}
variable "project" {}
variable "region" { default = "us-central1" }
variable "source_contents" {}

provider "google" {
  project = var.project
  region  = var.region
}

resource "google_workflows_workflow" "this" {
  name            = var.name
  region          = var.region
  source_contents = var.source_contents
}

output "name" { value = google_workflows_workflow.this.name }
