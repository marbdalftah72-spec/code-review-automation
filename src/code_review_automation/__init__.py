"""Code Review Automation platform."""
from .config import ReviewConfig, preset
from .models import Finding, FileReport, ProjectReport, Severity, Category
from .reviewer import ReviewEngine
from .api import CodeReviewAPI, make_wsgi_app
from .rules import list_rules, get_rule

__version__ = "1.0.0"
__all__ = ["ReviewConfig", "preset", "Finding", "FileReport", "ProjectReport",
           "Severity", "Category", "ReviewEngine", "CodeReviewAPI",
           "make_wsgi_app", "list_rules", "get_rule", "__version__"]
