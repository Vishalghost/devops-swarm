variable "name" {}
variable "location" { default = "eastus" }
variable "resource_group" {}

provider "azurerm" {
  features {}
}

resource "azurerm_logic_app_workflow" "this" {
  name                = var.name
  location            = var.location
  resource_group_name = var.resource_group
}

output "id" { value = azurerm_logic_app_workflow.this.id }
