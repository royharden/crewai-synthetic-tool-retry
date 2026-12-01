# CrewAI synthetic tool retry

A fixed warehouse lookup exercises CrewAI's tool retry path. The recovery case raises twice before returning `BIN-17` for `SYN-4401`. The negative control keeps raising through the retry limit and checks that CrewAI reports failure and leaves the success token absent.

The study passes a single structured action to `execute_tool_and_check_finality` with `function_calling_llm=None`. The tool uses in-memory synthetic values. CrewAI 1.15.33 at the reference commit supplies the retry implementation. [Reference commit](https://github.com/crewAIInc/crewAI/commit/97bbfb64811775a965304bda45c8ec0e8e4ef3a2)

## Run the fixture checks

The fixture checks use Python 3.10 or later and the standard library.

```sh
python -B -m unittest -v test_synthetic_retry.FixtureTests
```

## Run the CrewAI integration checks

Use an existing offline environment with CrewAI 1.15.33 and its dependencies installed from the pinned checkout. Use a fresh process with a clean temporary profile and outbound networking disabled. Set `CREWAI_STUDY_UPSTREAM` to the checkout root and confirm that `git -C "$CREWAI_STUDY_UPSTREAM" rev-parse HEAD` returns `97bbfb64811775a965304bda45c8ec0e8e4ef3a2`. The integration checks validate the version and where the relevant Python modules load from.

```sh
export CREWAI_DISABLE_TELEMETRY=true CREWAI_DISABLE_TRACKING=true
export OTEL_SDK_DISABLED=true PYTHON_DOTENV_DISABLED=true
python -B -m unittest -v test_synthetic_retry.CrewAIRetryTests
```

CrewAI is an upstream MIT-licensed dependency. Its notice is reproduced in [UPSTREAM-LICENSE.txt](UPSTREAM-LICENSE.txt).
