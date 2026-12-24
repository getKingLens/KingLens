all: commit

commit:
	./twqt src/ -o src/style.qss --inject src/main.py
	cat .github/workflows/build.yml
