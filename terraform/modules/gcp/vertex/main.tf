variable "name" {}
variable "project" {}
variable "region" { default = "us-central1" }

provider "google" {
  project = var.project
  region  = var.region
}

resource "google_vertex_ai_endpoint" "this" {
  name         = var.name
  display_name = var.name
  location     = var.region
}

output "endpoint_id" { value = google_vertex_ai_endpoint.this.id }
