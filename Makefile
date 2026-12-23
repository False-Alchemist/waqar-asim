PYTHON ?= python
.PHONY: reproduce test study
reproduce:
	$(PYTHON) fetch.py
	$(PYTHON) pipeline.py
	$(PYTHON) -m unittest discover -s tests -v
test:
	$(PYTHON) -m unittest discover -s tests -v
study:
	$(PYTHON) evidence.py $(if $(PDF),--pdf "$(PDF)")
