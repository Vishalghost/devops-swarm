variable "name" {}
variable "project" {}
variable "region" { default = "us-central1" }
variable "image" {}
variable "public" { default = false } # default: NOT public
variable "invokers" {
  type    = list(string)
  default = [] # e.g. ["serviceAccount:foo@bar.iam.gserviceaccount.com"]
}

provider "google" {
  project = var.project
  region  = var.region
}

resource "google_cloud_run_v2_service" "this" {
  name     = var.name
  location = var.region
  ingress  = "INGRESS_TRAFFIC_INTERNAL_LOAD_BALANCER"
  template {
    containers {
      image = var.image
    }
  }
}

resource "google_cloud_run_v2_service_iam_member" "public" {
  count    = var.public ? 1 : 0
  name     = google_cloud_run_v2_service.this.name
  location = google_cloud_run_v2_service.this.location
  role     = "roles/run.invoker"
  member   = "allUsers"
}

resource "google_cloud_run_v2_service_iam_member" "invoker" {
  for_each = toset(var.invokers)
  name     = google_cloud_run_v2_service.this.name
  location = google_cloud_run_v2_service.this.location
  role     = "roles/run.invoker"
  member   = each.value
}

output "url" { value = google_cloud_run_v2_service.this.uri }
