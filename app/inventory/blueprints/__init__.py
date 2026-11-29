from inventory.blueprints.auth_bp import bp as auth_bp
from inventory.blueprints.catalog_bp import bp as catalog_bp
from inventory.blueprints.dashboard_bp import bp as dashboard_bp
from inventory.blueprints.legacy_bp import bp as legacy_bp
from inventory.blueprints.ops_bp import bp as ops_bp
from inventory.blueprints.reports_bp import bp as reports_bp

ALL_BLUEPRINTS = (auth_bp, dashboard_bp, catalog_bp, ops_bp, reports_bp, legacy_bp)