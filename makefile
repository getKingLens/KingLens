all: commit

commit:
	./twqt src/ -o src/style.qtcss --inject src/main.py
	pip freeze > requirements.txt
	cat .github/workflows/build.yml
