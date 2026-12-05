"""SIPD: Sector-integrated Portfolio Decarbonisation.

Projects a company's product-portfolio emissions under coupled-sector decarbonisation
pathways and separates market-driven from company-attributable reductions.

Method: Fugger, T. (2026). Sector-integrated Portfolio Decarbonisation for Automotive
OEMs. Dissertation, TU Braunschweig. ISBN 978-3-8027-8423-1.
"""
from .case import Case, CaseError, load_case
from .model import Results, run

__all__ = ["Case", "CaseError", "Results", "load_case", "run"]
__version__ = "0.1.0"
