variable "name" {}
variable "location" { default = "eastus" }
variable "resource_group" {}
variable "model_name" { default = "gpt-4o" }
variable "model_version" { default = "2024-08-06" }

provider "azurerm" {
  features {}
}

resource "azurerm_cognitive_account" "this" {
  name                = var.name
  location            = var.location
  resource_group_name = var.resource_group
  kind                = "OpenAI"
  sku_name            = "S0"
}

resource "azurerm_cognitive_deployment" "this" {
  name                 = var.model_name
  cognitive_account_id = azurerm_cognitive_account.this.id
  model {
    format  = "OpenAI"
    name    = var.model_name
    version = var.model_version
  }
  sku {
    name     = "Standard"
    capacity = 10
  }
}

output "endpoint" { value = azurerm_cognitive_account.this.endpoint }
output "deployment" { value = azurerm_cognitive_deployment.this.name }
