SCENE ?= right
POLICY ?= M2

.PHONY: setup demo
setup:
	docker build --platform linux/amd64 $(BUILD_ARGS) -t ee5271-course:humble .

demo:
	./scripts/run $(SCENE) $(POLICY)
