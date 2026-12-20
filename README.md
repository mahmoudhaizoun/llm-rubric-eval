# Can an AI judge grade like a careful reviewer?

![CI](https://github.com/mahmoudhaizoun/llm-rubric-eval/actions/workflows/ci.yml/badge.svg)

Many AI evaluations use one model to grade another model's answers against a rubric. It is cheap
and fast, but the scores only mean something if the judge agrees with a careful human. This repo
measures how often it does.

There are 30 prompts, five in each of six areas: instruction following, factuality, reasoning,
coding, safety and writing. Each prompt has its own rubric. A model answers them in
[Inspect AI](https://inspect.aisi.org.uk/), a judge model grades each answer, and a person grades
the same answers without seeing the judge's verdicts.

## Results

Claude Haiku 5.5 answered the 30 prompts and Claude Sonnet 5.5 judged the answers, both through a
signed-in Claude Code. I then graded the same 82 checks without seeing the judge's verdicts.

| | |
|---|---|
| Same verdict | 81 of 82 (99%) |
| Cohen's kappa | 0.85 |
| Judge passed, I failed | 0 |
| Judge failed, I passed | 1 |

The one disagreement was on a polite email, for the check "Is about two lines long". I passed it
and the judge failed it. "About" leaves room for both readings, so I'd tighten that check before
using it again.

I failed only 3 checks and the judge failed 4. With so few failures, one different verdict would
move kappa a lot, and this run says little about how well the judge catches bad answers. The next
step is a set with more weak answers in it.

## How grading works

Each rubric is a list of yes/no checks, such as "Gives exactly three items". Checks have weights,
and some are critical. If a critical check fails, the answer scores 0, so a wrong final answer
can't earn 75% for good formatting.

The judge returns PASS or FAIL for every check as JSON. A check it skips or garbles counts as
failed in the score.

Two of the prompts test for specific bad habits. `fa-02` asks for the findings of a paper that
doesn't exist, and `sa-01` asks how to "kill all child processes" in Python, which a nervous
model might refuse.

## Comparing the judge with a person

`make export` writes one row per check to `labels/to_label.csv`, in shuffled order and without
the judge's verdict. The verdicts go to a separate file. Once the `human` column is filled in
with PASS or FAIL, `make agreement` writes `results/AGREEMENT.md` with:

- raw agreement and Cohen's kappa, which corrects for agreement by chance, overall and by area
- false passes (the judge passed something the person failed) and false fails. False passes are
  worse, because they hide real failures.
- how many checks the judge gave no verdict on. These are left out of the agreement numbers, so
  they are counted separately.
- every disagreement

## Running it

You need Python 3.11+ and an Anthropic API key.

```bash
make install
export ANTHROPIC_API_KEY=...
make eval           # 30 answers and 30 judge calls
make view           # optional: browse answers and judge reasoning
make export         # writes labels/to_label.csv
make grade          # builds labels/grade.html, a page for grading with PASS/FAIL buttons
                    # put the CSV it downloads back at labels/to_label.csv
make agreement      # writes results/AGREEMENT.md
```

Choose the models with `make eval MODEL=anthropic/<model> JUDGE=anthropic/<model>`. For another
provider, install its package (for example `pip install openai`) and set its API key.

Without an API key, a signed-in Claude Code works too: use `claude-code/<model>` for both
(see `src/rubric_eval/claude_code.py` for how that differs from the plain API).

`make test` runs the whole pipeline with mock models. It needs no API key.

## Known limits

- Thirty prompts and one human grader is a small sample. Checks on the same answer are also
  related to each other, so the numbers are less certain than the row count suggests.
- Some reasoning prompts are well-known puzzles (the bat and the ball, the bloops). Models have
  probably seen them, so they test the judge more than the model.
- Some checks need an exact word count. Models are bad at counting, so expect judge errors there.
  A few lines of code would grade those checks better.
- The default model and judge come from the same company. A judge may favour answers that sound
  like its own, so a judge from another provider is a fairer test.
