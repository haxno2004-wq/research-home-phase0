from modules.income.agent import run as income_run
from modules.trading.agent import run as trading_run
from modules.content.agent import run as content_run
from modules.digital_products.agent import run as digital_products_run
from modules.research_saas.agent import run as research_saas_run

PLUGINS = [
    {"id":"income","name":"Income Workflows","description":"Organise and validate income ideas and repeatable workflows.","run":income_run},
    {"id":"trading","name":"Paper Trading Lab","description":"Analyse an OHLCV CSV and produce educational paper-trading signals. No live orders.","run":trading_run},
    {"id":"content","name":"Faceless Content Studio","description":"Create a structured brief for a faceless content workflow.","run":content_run},
    {"id":"digital_products","name":"Digital Product Factory","description":"Turn a topic into a product validation and production checklist.","run":digital_products_run},
    {"id":"research_saas","name":"Academic Research SaaS","description":"Plan research workflows, literature review and computational experiments.","run":research_saas_run},
]

def get_plugins():
    return PLUGINS

def get_plugin(module_id):
    return next((p for p in PLUGINS if p["id"] == module_id), None)
