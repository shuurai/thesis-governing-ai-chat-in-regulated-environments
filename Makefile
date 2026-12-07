.PHONY: help pdf final docx tex status lint hooks clean

help:
	@echo "make pdf | final | docx | tex | status | lint | hooks | clean"

pdf:
	tools/build.sh --draft

final:
	tools/build.sh --final

docx:
	tools/build.sh --draft --format docx

tex:
	tools/build.sh --draft --format tex

status:
	python3 tools/status.py --write-readme

lint:
	python3 tools/lint-public.py

hooks:
	tools/install-hooks.sh

clean:
	rm -rf build dist
