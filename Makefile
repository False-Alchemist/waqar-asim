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

.PHONY: phase3
phase3:
	$(PYTHON) fetch.py
	$(PYTHON) -m phase3.download
	$(PYTHON) -m phase3.prices
	$(PYTHON) -m phase3.prices --forward
	$(PYTHON) -m phase3.replay
	$(PYTHON) -m phase3.score
	$(PYTHON) -m phase3.audit
	$(PYTHON) -m phase3.replay --forward
	$(PYTHON) -m phase3.results
	$(PYTHON) -m phase3.cap
	$(PYTHON) -m phase3.export
	$(PYTHON) -m unittest discover -s tests

.PHONY: alex alex-local
alex:
	$(PYTHON) -m alex.data --download
	$(MAKE) alex-local
alex-local:
	$(PYTHON) -m alex.generate
	$(PYTHON) -m alex.run
	$(PYTHON) -m unittest discover -s tests -p "test_alex*.py"

.PHONY: alex-report
alex-report: alex
	$(PYTHON) -m alex.follow
	$(PYTHON) -m alex.publish
	$(PYTHON) -m unittest discover -s tests -p "test_alex*.py"
