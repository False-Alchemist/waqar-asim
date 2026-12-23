PYTHON ?= python
.PHONY: reproduce test study selection
reproduce:
	$(PYTHON) fetch.py
	$(PYTHON) pipeline.py
	$(PYTHON) -m unittest discover -s tests -v
test:
	$(PYTHON) -m unittest discover -s tests -v
selection:
	$(PYTHON) selection.py
study: selection
	$(PYTHON) evidence.py $(if $(PDF),--pdf "$(PDF)")
