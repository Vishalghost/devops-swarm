variable "name" {}
variable "location" { default = "eastus" }
variable "resource_group" {}
variable "kind" { default = "CognitiveServices" }

provider "azurerm" {
  features {}
}

resource "azurerm_cognitive_account" "this" {
  name                = var.name
  location            = var.location
  resource_group_name = var.resource_group
  kind                = var.kind
  sku_name            = "S0"
}

output "endpoint" { value = azurerm_cognitive_account.this.endpoint }
output "key" {
  value     = azurerm_cognitive_account.this.primary_access_key
  sensitive = true
}
