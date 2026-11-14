# My catalog of AI patterns

Patterns of model-written prose and code that `tropes.md` leaves out, from my own feedback. The "Check" column has a regex where one works, and "judge" where someone has to read it.

For a PR description, comment, ticket, report, or doc, the Prose sections apply, down to "Code: names". The regex finds a pattern, and a match isn't always wrong: a word in its plain sense stays, such as a page named "landing page".

## Prose: sentence shape

| Pattern | Example | Plain version | Check |
|---|---|---|---|
| A run of negatives | "Nothing loads early. No request is sent. None of the cards hold data." | "Evidence loads when the card opens." | Count of `\b(no\|none\|nothing\|never)\b` in a paragraph |
| A colon that joins two clauses | "The result is simple: it works." | "It works." | `[a-z]: [a-z]` outside tables and lists |
| A semicolon that balances two halves | "Tests check code; evals check models." | Two sentences | `; [a-z]` |
| The same two-part contrast, sentence after sentence | "The plugin does A, and the session does B." three times in a row | State each once | judge |
| A reason hung on every sentence | Each bullet ends in "since", "so that", or "because" | Give a reason where the reader would ask for one | Share of lines matching `, (since\|so\|because) ` |
| A counted preamble | "The new library gives three things the old one doesn't:" "Four things come with it:" And as a slide title, "3 reasons this works". Also the count tucked into the sentence before the list: "The login test covers six rows of the table: expired tokens, empty passwords, ..." | Start with the first item. The reader can count | `\b(two\|three\|four\|five\|six\|seven\|\d+) (things\|reasons\|changes\|ways\|parts\|steps\|points\|kinds)\b[^.]*[:.]` |
| A "which means" chain | "X, which means Y, which means Z." | "X, so Z." | `which means` twice in a sentence |
| Paired connectives | "both fast and safe", "not only X but also Y" | "fast and safe" | `\bboth\b.*\band\b`, `not only` |
| An abstract noun as the subject | "The combination of caching and batching enables faster loads." | "Caching and batching make loads faster." | `The (combination\|use\|addition\|introduction) of` |
| An opening participle | "Building on this, the team added a cache." | "The team then added a cache." | `^[A-Z][a-z]+ing [a-z ]+, ` |
| An aside in brackets in most paragraphs | "(as noted above)", "(more on this later)" | Cut it or make it a sentence | Count of `\([a-z]` per paragraph |
| An aside between commas that pauses a short sentence for emphasis | "One full run, with every file it wrote, is in examples/." | "examples/ has the files from a full run." | `^[^,.]{3,40}, with [^,.]{3,40}, (is\|are\|has\|have)\b` |
| A second fact joined on with "and what no" | "Claims cite a source, and what no source settles is marked as an assumption." | "Each claim cites a source. A claim with no source is marked as an assumption." | `, and (what\|whatever\|anything) (no\|nobody\|nothing)\b` |
| A stock frame around a tradeoff | "The cost is that the cache can serve a stale price." "The tradeoff is", "The downside is" | The drawback as a fact: "The cache can serve a price up to 60 seconds old." | `\bthe (cost\|tradeoff\|trade-off\|downside\|catch) is\b` |
| A verdict appended to a fact | "All 14 tests passed, which is the result you want." "as it should be", "which is reassuring" | The fact alone: "All 14 tests passed." | `, which is (the result\|what) you want\|as it should be\|which is reassuring` |
| Connectors that sound like analysis | "for the same structural reason", "by the same token", "for related reasons", "exactly that case" | The reason itself: "The second chart is empty because its query filters on a column the view doesn't have." | `\b(for the same (structural )?reason\|by the same token\|for related reasons)\b` |
| A double hyphen as a dash | "The problem -- and it shows in the logs -- is the retry." | Two sentences, or commas | ` -- ` |
| One metaphor used again and again | Walls and doors in every section of one article | Use it once, or name the thing | judge |
| The history of the work in a reference doc | "The Dockerfile that pins the base image by tag is the remaining wart." "An earlier draft used two containers." "Setup now includes a config section." "These results are from before the sandbox, and the mocks have changed since." | The rule a cold reader needs: "A Dockerfile that pins the base image by tag gets a different image when the tag moves." | `\b(remaining\|an earlier (draft\|version)\|no longer\|used to\|now (has\|includes\|supports\|reads)\|from before\|(has\|have) changed since)\b`, then judge |
| A closing line that tells the reader not to worry | "The index is missing, but nothing is affected today." "no action needed", "safe to ignore" | The measurement: "The index is missing. The table has 400 rows and the query takes 3 ms." | `\b(no action needed\|safe to ignore\|nothing (is\|was) affected)\b` |
| A sentence that announces the next paragraph | "The loader changed along the way." "One guard came with it." "There is also the matter of retries." | Open with the content: "The loader lists the bucket with one call." | judge |
| "So" closing sentence after sentence | "Parsing runs first, so the plugin never sees it. The token isn't listed, so it stays, so the group has both." | Two sentences, or "because" with the reason first | Count of `, so ` in a paragraph |
| A sentence told backwards | "The skills, the agents, and the scripts point here, so a format is changed in one place", as the opening of a folder's index. It says who uses the thing and why it was built, and leaves out what it is | What the reader came for: "The format of each file, comment, and report the harness writes" | judge: does the sentence start from the thing the reader is looking at, or from who uses it and why it was made? |
| "You" and a vague "it" in docs | "It can check Slack every minute." "You get a draft." "It doesn't save your history. It isn't an app." | The thing and its verb: "A cron job checks Slack every minute." "The draft skill writes the reply." "Slack history isn't saved." | `(^\|[.!?] \|- )(It('s)?\|You(r\|'re)?)\b`, for a README, a docs page, or a description. Messages to a person are fine |
| A bare "this", "that", "these", or "those" that points back at an earlier sentence. The reader has to look back and remember what it meant | "The job retries three times. That comes from the queue's timeout." "This means the cache is stale." | Name the thing again: "The job retries three times because the queue times out after 30 seconds." "A failed refresh leaves the cache stale." The word with its noun stays, such as "this job" | `(^\|[.!?;] )(This\|That\|These\|Those) (is\|was\|are\|were\|can\|will\|would\|should\|[a-z]+s)\b`, then judge |
| "It", "they", "them", "one", or "there" where the reader has to look back and work out what's meant | "Each one changed the schema, and the loader had to learn it again." "The job can run there overnight", after a cluster and a region were both named | Repeat the noun, even when it feels repetitive. It's easier to read and says exactly what's meant: "Each migration changed the schema, and the loader had to read the schema again." "The job can run on the cluster overnight." | judge: could the word mean two nouns, or a noun more than a sentence back? |
| A sentence that takes two reads | "The job that the scheduler that the deploy script configures starts fails when the token the vault issues expires." | Put each subject next to its verb, with one idea in a sentence: "The deploy script configures the scheduler, and the scheduler starts the job. The job fails when the vault's token expires." | judge: read it once at speaking pace. Is every subject next to its verb, and is the point clear by the period? |
| A sentence built so it needs extra small words: "the", "of the", "it", "its", or a word the sentence reads fine without, such as an optional "that" | "the lineage of the data". "The thing the job does on every run is check the schema of the table." "Retries are the work the client does best." "I confirmed that the job could still fail." "most of the failed runs". "having been on the receiving end of a schema change" | Rebuild the sentence around its subject and verb, then cross out every word it reads fine without: "data lineage". "On every run, the job checks the table's schema." "Retries are what the client does best." "I confirmed the job could still fail." "most failed runs". "having been through a schema change" | `\bthe \w+ of the \w+\b`, `\b(most\|some\|many\|all) of the\b`, `\b\w+ed that\b`, and `\b(The\|the) (thing\|habit\|part\|work\|way) (that )?\w+ \w+ .* (is\|are\|was)\b`, then judge |
| A label, a colon, then the fact | "Result: the row never matches." "Cause: the port dropped the guard." "Status: green." | The sentence with its verb: "The row never matches." "The port dropped the guard." Headings, table cells, and key-value pairs stay | `^(Result\|Cause\|Status\|Scope\|Fix\|Impact): ` |
| Code given motives | "The arm claims the value", "the token survives", "the check waits", "teaching the script" | The mechanism: "The first arm matches the value", "extending the script" | `\b(claims\|survives\|teach(es\|ing)?\|disagrees with\|knows about)\b`, then judge |
| A time stamp that goes stale | "currently", "for now", "at the moment", "as of now", "so far", "these days" in a doc that outlives the day | The condition: "Both are pinned by one tag because both are in this repo." | `\b(currently\|for now\|at the moment\|at present\|as of now\|so far\|these days)\b` |
| A difference asserted and not given | "The v2 tags mean something else." "It behaves differently." "for other reasons" | The difference: "A dev build sorts before its release, so 0.1.0.dev7 comes before 0.1.0." | `\b(something else\|differently\|a separate thing\|for other reasons)\b` |
| A fact that excuses your own bug | "The push is rejected. This has never fired." "no one has hit it yet", "the window is small" | The trigger and what it reaches: "The push is rejected after the publish, so the version is on the index and no commit names it." | `\b(has never fired\|no one has hit\|nobody runs\|the window is small)\b` |
| Arguing against your own change | "This is only worth doing to", "arguably unnecessary", "a nice-to-have", "not strictly needed" | What the change does and what happens without it | `\b(only worth doing\|arguably unnecessary\|nice-to-have\|not strictly (needed\|necessary))\b` |
| Prose wrapped at a fixed column where the viewer reflows | A PR description broken every 78 characters | One line for each paragraph. Fixed wrapping only in commit messages and code comments | Lines of 70 to 80 characters that end mid-sentence |
| "Nothing" as the object of a verb | "A deploy writes nothing." "The flag changes nothing." | The plain negation: "A deploy doesn't write any data." | `\b[a-z]+(s\|ed) nothing\b` |
| "Nothing" or "nobody" as the subject | "Nothing installs the package." "Nobody edits the list." | The thing that doesn't happen: "No job installs the package." | `\b(nothing\|nobody\|no one) [a-z]+s\b` |
| A sentence that describes what's right below it | "The flow starts with the caller" above a diagram of the flow. "The table below lists each flag." | Open with the diagram, the table, or the example | The line above a table, a code block, or a picture. judge: does it say anything the thing under it doesn't? |
| A sentence that sums up the material before giving any of it | "All of it is plain text in two folders." | The two folders by name, and the files in each | `\b(all of (it\|this\|them)\|everything here) (is\|are)\b` |
| A "made up" label on what's already clearly an example | "Both samples are made up." "With made-up ids." "Sample output:" | The example, with no real data in it. Keep the label when a reader could take it for real data | `\b(made[- ]up\|sample (output\|data)\|fictional)\b` |
| A heading that names nothing | "Files", "Overview", "Details", "How it gets recorded" | The contents: "Log files and who writes them" | Headings of one general noun, or that start with a question word |
| A link followed by a pitch for the page | "Workflow: each step in detail, with a diagram and the output" | A few words on what's there: "Workflow: the steps from message to reply" | Words after each link in a list of links |
| A caption or heading line that sells what's under it | "One ticket, from the ask to a PR that's ready for review." | No caption when the heading already says what it is, or the plain fact: "A run on one ticket" | judge |
| A page or file that "has" its contents | "[Workflow](docs/workflow.md) has each stage step by step." "[Setup](docs/setup.md) has updating, the install, and permission prompts." The same with holds, covers, lists, or follows | Cut it when the page is already in the doc links. Otherwise say what to do: "To unlock a file, see Locks." | `\]\([^)]*\) (has\|have\|holds?\|covers?\|lists?\|follows?)\b` |
| A deep link in running text | A link to one heading of another page in the middle of a paragraph, such as "tests [some piece of that](evals/README.md#goal)" | Plain text, with one link to the page in the doc links at the end. A deep link is fine in a fix the reader has to follow | `\]\([^)]+#[^)]+\)`, then judge |

## Prose: word choice

| Pattern | Example | Check |
|---|---|---|
| Candor markers | "honestly", "frankly", "to be fair", "the honest answer is", "Honest status:", "real talk", "being upfront", "one honest caveat" | `\b(honest(ly)?\|frankly\|to be fair\|candidly\|real talk\|upfront\|caveats?)\b` |
| "Real" and "actually" as stress | "the real test", "what actually matters" | `\b(real\|actual\|actually\|really)\b` |
| "Real" set against a test or an example | "a real solution brief", "the cases don't match real use", "a real run". Write "a solution brief", "a run" | `\breal (use\|run\|world\|one)\b` |
| Minimizers | "simply run", "just add", "it only takes" | `\b(simply\|just\|merely)\b` |
| Importance adjectives | "key", "core", "critical", "crucial", "essential" | `\b(key\|core\|critical\|crucial\|essential\|vital)\b` |
| A count nobody asked for | "41 of 42 pages import the old button, 12 in admin and 29 in the dashboard." "The search made 57 requests." "The change touched 48 files and 94 lines." Write the finding: "Every page but one imports the old button." Keep a number the reader will act on | judge: each number in the decision part is one a requirement, a cost, or a date depends on. Numbers per 100 words |
| A link on every name | A table where each test, file, or folder name links to its own page, and the folder is already linked above it. The same folder linked four times on one page. A general term linked to its home page, such as "[MCP](https://modelcontextprotocol.io) servers", which a reader can look up. Leave the term as plain text, link the folder once, and write the names in backticks. Link a page the reader is being sent to | Links per 100 words, and the same target linked twice on a page |
| Doublets | "clear and concise", "simple and clean", "safe and reliable" | judge |
| Verdict words | "exactly", "precisely", "ultimately", "in practice" | `\b(exactly\|precisely\|ultimately\|in practice)\b` |
| "Such as" after most general statements | "a tool, such as a linter, a formatter, or a type checker" | Count of `such as` per 100 words |
| "Worth" | "worth a look", "worth doing", "worth keeping" | `\bworth\b` |
| Stacked hedges | "may potentially", "could possibly", "might arguably" | `\b(may\|might\|could) (potentially\|possibly\|perhaps\|arguably)\b` |
| Vague counters | "one thing to settle", "a few things stand out", "a couple of notes" | `\b(one thing\|a few things\|a couple of)\b` |
| "Rides with" and "lands" | "The migration rides with the same PR." "Once the PR lands." "The critique lands." Write "is in the same PR", "is merged", "is right" | `\brid(e\|es\|ing) (along )?with\b`, `\bland(s\|ed\|ing)?\b` |
| "Genuinely" | "a genuinely hard problem", "genuinely useful". Give the reason: "the problem has no closed-form solution" | `\bgenuine(ly)?\b` |
| Finished-work idioms | "nailed down", "locked in", "dialled in", "buttoned up". Write what happened: "confirmed", "found the cause" | `\b(nailed down\|locked in\|dial+ed in\|buttoned up)\b` |
| Dramatic metaphors for ordinary work | "branch surgery", "archaeology", "spelunking", "war room", "deep dive". Name the action: "rebasing the branch onto main" | `\b(surgery\|archaeology\|spelunking\|war room\|deep dive)\b` |
| Asserting that a point is clear | "The truth is simple." "The reality is simpler." "The metrics are clear." And the reveal: "none of them is the real story" | `\b(the (truth\|reality) is\|is clear\|clearly\|obviously)\b` |
| A fancy word where an everyday one works | "usage" for "use", "functionality" for "feature", "prior to" for "before", "commence", "facilitate", "in order to", "a myriad of", "it is imperative that", "endeavor". The test is whether anyone talks like that. Write "Use of the cache halves the load time". A `## Usage` heading and a set term such as "token usage" stay | `\b(usage\|functionality\|prior to\|commenc(e\|es\|ed\|ing)\|facilitat(e\|es\|ed\|ing)\|in order to\|a myriad of\|it is imperative\|endeavou?r)\b`, then judge |
| "Holds", "carries", and "keeps" for any relation | "The environment holds the reviewers." "Every schema carries the tag." "The notes carry the rules." "The service keeps a log of each request." "A flag keeps the build fast." Write has, lists, saves, stores, or leaves, or say what stays true: "the build stays fast". "Keep" for not cutting something is fine: "the editor keeps every number" | `\b(holds?\|carr(y\|ies)\|ke(eps?\|pt))\b`, then judge |
| "Live" and "lives in" | "nothing is live today", "the live setup", "so grants live in code". Write deployed, running, or reachable, and "is in" | `\blive[sd]?\b` |
| "Deliberately" | "Deliberately manual." "by design", "intentionally", "consciously", "on purpose". Give the constraint: "The retry count is low because the caller times out after 30 s" | `\b(deliberately\|intentionally\|consciously\|by design\|on purpose)\b` |
| Naming the act of writing | "spell out the version format", "the docs should call out the limit", "clarify that". Write the fact: "The limit is 200 kB" | `\b(spell(s\|ed)? out\|call(s\|ed)? out\|clarif(y\|ies) that)\b` |
| "Gotcha" and "footgun" | "One gotcha: the keys differ." "sharp edge", "trap", "landmine", "here be dragons", "bites you". Write what breaks: "The loader lowercases the key and the seed doesn't, so the join drops every row" | `\b(gotchas?\|footguns?\|sharp edges?\|traps?\|landmines?\|here be dragons\|bites? you)\b` |
| "By hand" | "a grant made by hand", "the hand steps". Write "manual", or name the UI or the CLI | `\b(by hand\|hand steps?\|hand-(rolled\|edited))\b` |
| "Waits on" and "blocked on" for a step that is only next | "A full run waits for the first dataset." A reader looks for who is holding it up. Write the state and the next action | `\b(waits? (on\|for)\|blocked on\|pending on)\b` |
| A verdict on your own work | "earns its place", "pulls its weight", "justifies the complexity", for the other option "buys nothing", and for a payoff "buys us", "gets us", "unlocks". Write what it does: "The extra table saves a join on every read" | `\b(earns? its (place\|keep)\|pulls? its weight\|(buys\|gets) us\|buys nothing\|unlocks)\b` |
| Necessity by metaphor | "load-bearing", "doing real work", "structural", "carries weight", "holds things together", and the reverse, "vestigial", "dead weight", "decoration". Write what breaks without it | `\b(load-bearing\|doing real work\|carries weight\|vestigial\|dead weight\|decorati(on\|ve))\b` |
| "Wholesale" | "deletes the folder wholesale", "removed entirely", "outright". Give the number or the plain verb: "deletes all 14 files" | `\b(wholesale\|entirely\|outright)\b` |
| A vague count where the number is one command away | "a handful of docs", "several tests", "a few", "many", "a number of". Write "nine files", or the plural alone | `\b(a handful of\|several\|a few\|many\|a number of\|a couple of)\b` |
| "Neighbor" | "the neighboring arm", "disagrees with its neighbor". Name the other thing: "the `none` arm sorts first" | `\bneighbou?r(s\|ing)?\b` |
| "The X story" | "the auth story", "the testing story is solid", "the whole picture". Name what works: "Every stage has a test on its primary key" | `\bthe [a-z]+ story\b` |
| Quality adjectives with nothing to check | "clean", "solid", "sane", "elegant", "tidy", "proper", "reasonable", "straightforward" for code or a design. Write what the code does | `\b(clean\|solid\|sane\|elegant\|tidy\|proper\|reasonable\|straightforward)\b` |
| A tag that says the last sentence was the point | "and that's just it", "which is exactly the point", "that's the whole thing" | `\b(that's just it\|exactly the point\|the whole (thing\|point))\b` |
| "Shape" | "the shape of the name", "changed shape", "the same shape as before". Name the property: the format, the fields, the length | `\bshaped?\b` |
| "Parts" for software | "the parts and how they connect", "each part reads its own config", "the moving parts". Name them: "the API, the worker, and the queue". "Part of the question" is fine | `\b(the\|each\|every\|any\|which\|moving\|its) parts?\b` |
| "In step" for sync | "Keep the docs in step with the code." "The two copies stay in lockstep." Write "sync": "Sync the docs with the code." "In step 3" is fine | `\bin (lock)?step\b(?! \d)` |
| "Costs" | "that costs a rebuild", "costs nothing", "for free", "cheap". Write the effect: "Splitting the job adds a second checkout to every run" | `\b(costs?\|for free\|cheap)\b` |
| British spellings | "behaviour", "catalogue", "optimise", "labelled", "grey", "defence", "analyse", "acknowledgement". US spellings, except in a quote or a field name | `\b(behaviour\|colour\|centre\|catalogue\|licence\|grey\|defence\|analyse\|acknowledgement\|\w+ise[sd]?\|labelled\|cancelled)\b` |
| "Says" as a frame around a point | "That says the cache is the problem." "The result says a lot about the design." "The file says to skip it" for a file that has no such line. Write the literal thing: "The cache is the problem." For a source, its words in quotes, or the fact with its citation | `\b(that\|this\|which\|it) says\b`. Count of `\bsays?\b` per 100 words |
| Mood adverbs the lists miss | "cleanly", "neatly", "nicely", "smoothly", "gracefully" | `\b(cleanly\|neatly\|nicely\|smoothly\|gracefully)\b` |
| "Gets" for a thing that's being built or changed | "The API gets a new export route." "Each option gets its own row." "The dashboard gets a filter." Who adds what, or the plain verb: "I'll add an export route to the API", "each option has its own row". "Get" for a person receiving something is fine | `\bgets? (a\|an\|its\|one\|two\|the) ` with a thing as the subject |
| A sales invitation, such as "Bring your" or "Let a team of" | "Bring a problem brief, let a team of agents work out the options, and approve the design." Write "Agents research a problem brief, compare the options, and write up the solution." | `^\W*(Bring\|Let\|Hand) (a\|an\|your\|the)\b` |
| "Handed" and "hands" for getting or giving anything | "engineers who are handed a problem", "what each step hands the next". Keep "handoff" for work passing from one team to another. Write "the handoff from product to engineering", "what each step gives the next" | `\bhand(s\|ed)\b` |
| "Settles" and "settled" for answering or deciding | "what no source settles", "a test to settle it", "once the thread is settled". Write answers, shows, confirms, or decides: "a test that shows which one is right" | `\bsettl(e\|es\|ed\|ing)\b` |
| Stock phrases for an opinion | "seems like a good fit", "the changelog stays the record". Write "I like it", "we still write every change to the changelog" | `\b(seems like a good fit\|stays the record)\b` |
| Research told as a discovery | "I dug up the old doc", "I was surprised to see". Write it as something the user knows: "the old doc has the limit" | `\bI (dug up\|was (surprised\|startled))\b` |
| A vague verb for how one thing causes another | "Merging it touches the docs folder and fires the publish job." "The flag drives the behavior." "The change hits every service." Write the rule that connects them: "Merging it changes the docs folder, which matches the publish job's path filter" | `\b(touch(es\|ed)\|fires\|drives\|hits)\b`, then judge |
| A vague verb for how two things relate | "Names follow the doc." "One group gives a person the bucket." "The data reaches the workspace." "The page covers billing." "They serve every region." Write the relation: "The names are the ones the doc defines", "membership in one group grants access to the bucket" | `\b(follows?\|serves?\|reach(es)?\|gives?\|covers?\|puts?)\b`, then judge |

## Prose: habits in a reply

| Pattern | Example | Check |
|---|---|---|
| Praise as the first words | "Great question", "You're right", "Good catch" | `^(Great\|Good\|You're (absolutely )?right)` |
| An offer as the last line | "Want me to add it?", "Say the word and I'll do it", "Happy to add it", "Let me know if" | Last line matches `(Want me to\|Say the word\|Happy to\|Let me know)` |
| A verdict label | "Bottom line:", "Net:", "Short version:" | `^(Bottom line\|Net\|Short version\|TL;DR):` |
| A table or headings on a three-sentence answer | A two-row table that restates one sentence | judge |
| Bullets all the same length and grammar | Five bullets of eight words, each "Verb the noun" | judge |
| Ordinary words in quotes | the "right" way, a "simple" fix | `"[a-z]+" (way\|fix\|approach\|answer)` |
| One italic word in each paragraph for stress | "This is the *only* place it runs." | Count of `\*[a-z]+\*` |
| How long it took or how hard it was | "It took a while to spot", "after some digging", "eventually", "several hours in", "hard-won", "painstaking", "long-overdue" | `\b(took a while\|after some digging\|eventually\|hours in\|hard-(won\|fought)\|painstaking(ly)?\|long-overdue)\b` |
| Announcing that a point deserves a mention | "Worth saying I haven't run it." "One thing to flag: the lockfile is out of date." | `\b(worth (saying\|flagging\|mentioning)\|one thing to (flag\|note))\b` |
| Exclamation points and emoji | "This is a bit slower!" with a rocket | `!\s\|[\x{1F300}-\x{1FAFF}]` |
| Work priced in people and time | "A full rewrite would be 4 to 8 engineer-months." "Out of scope for this pass, worth a follow-up ticket." | `\b(engineer-(days\|weeks\|months)\|sprints?\|headcount\|follow-up ticket\|out of scope for this)\b` |
| Suggesting a stop with work left | "Good progress today. Want to pick this up tomorrow?" "This is a good stopping point." Go on to the next item: "The schema is committed. Starting on the loader." | `\b(pick (this\|it) (back )?up (tomorrow\|later)\|good stopping point\|next session\|call it a day)\b` |
| Giving up early | "I couldn't find the config", after one search. "That isn't possible from here", with no command tried. "I fixed the first three, and the rest follow the same pattern." Try the other ways first and finish every item. If it's still stuck, write what was tried and the error: "I searched both repos and the wiki for the config and found none" | `\b(couldn't (find\|access)\|isn't possible\|the rest (follow\|are similar)\|left as an exercise)\b`, then judge: does it name what was tried, and is every item done? |
| A guess stated as a fact | "The retry wrapper handles this", from someone who never opened the retry code. Write "I think the retry wrapper handles this, but I haven't read it" | judge: each flat claim was checked |
| A hedge on a fact that was checked | "This might be a bit slower", after timing it. Write "This is slower", with the number | `\b(might\|maybe\|a bit\|I think\|probably)\b`, then judge |

## Code: names

| Pattern | Example | Plain version | Check |
|---|---|---|---|
| A figurative file name | `world.json`, `universe.yaml`, `seed.json`, `golden.json`, `oracle.py` | `input.json`, `expected-output.json` | File names matching `(world\|universe\|seed\|golden\|oracle\|magic)` |
| A vague container name | `data.json`, `info`, `result`, `payload`, `context`, `state` | What it holds, such as `tickets.json` | `\b(data\|info\|result\|payload\|stuff)\b` as a whole name |
| A role name on something with one job | `EmailManager`, `SyncOrchestrator`, `RuleEngine`, `EventHub` | The verb it does, such as `send_email` | `(Manager\|Orchestrator\|Engine\|Hub\|Handler)\b` on a class with one public method |
| A grab-bag module | `utils.py`, `helpers.py`, `common.py`, `misc.py` | A module named for what its functions share | New file named `(utils\|helpers\|common\|misc)` |
| A version word in a name | `new_parser`, `improved_`, `enhanced_`, `_v2`, `_final` | Replace the old one under the same name | `(new_\|improved_\|enhanced_\|_v2\|_final\|_old)` |
| Drama in a name | `nuke()`, `blast()`, `magic_sort`, `smart_cache`, `super_client` | `delete_all()`, and drop the adjective | `\b(nuke\|blast\|magic\|smart\|super)_?` |

## Code: comments

| Pattern | Example | Plain version | Check |
|---|---|---|---|
| A decision or ticket retold | `# Per PORT-447 we decided to load on open, so this no longer fetches on mount` | No comment. The commit message and the ticket hold it | Comment matching `[A-Z]+-\d+\|decided\|agreed\|as discussed\|per the` |
| What the code used to do | `# Previously this retried three times. Now it retries once` | No comment | `(previously\|used to\|no longer\|was changed\|now we)` |
| A comment longer than the code under it | Eight lines above a three-line function | One line on what the reader can't see from the code | Comment lines over code lines, per function |
| A comment that reads the line aloud | `# Loop over the tickets` above `for ticket in tickets:` | No comment | judge |
| A docstring that repeats the signature | `"""Gets the user by id. Args: id: the id of the user. Returns: the user."""` | One line, or none | judge |
| A note to the reviewer left in the file | `# Note: this is the simplest approach that works`, `# This is intentional` | No comment | `(Note:\|NOTE:\|intentional\|for simplicity\|for clarity)` |
| A comment that vouches for a value | `timeout = 30  # a reasonable default`, `# sensible default`, `# should be enough for most cases` | No comment, or where the number comes from: `# the gateway closes idle connections at 30 s` | `(reasonable\|sensible\|sane\|good) default\|should be (enough\|fine\|sufficient)` |
| A banner | `# ===== Helpers =====` | A blank line | `^\s*# ?[=\-#*]{4,}` |
| A status mark in output or logs | `print("\u2705 Done!")`, `"\U0001F680 Starting"` | `print("done")` | Any emoji in a string literal |
| A reason dressed up | `# Runs before the gate so a typo fails without spending a reviewer's attention on it` | `# Fail a bad tag before review` | judge |
| A block of prose above config that the config already shows | Five lines on why deploy and run are separate, above a three-line step | `# Deploy only. run.yml builds the data.` | Comment lines above a block outnumber its lines |

## Code: structure

| Pattern | Example | Check |
|---|---|---|
| A guard for something that can't happen | `if x is None: return` right after `x = Thing()` | judge |
| A fallback that hides a failure | `except Exception: return []`, `value = cfg.get("key", "")` for a required key | `except (Exception)?:\s*(pass\|return)` |
| A flag or parameter nothing passes | `def load(path, strict=False, verbose=False)` with one caller that passes neither | judge |
| A wrapper that only forwards | `def get_user(id): return client.get_user(id)` | judge |
| A helper used once | A ten-line function called from one place, a line below it | judge |
| Old and new kept side by side | `parse()` and `parse_v2()`, with `parse()` unused | Pairs of names that differ by a version word |

## Code: tests

| Pattern | Example | Plain version | Check |
|---|---|---|---|
| Tests written to raise coverage | A change to one function comes with a test for each getter and branch in the file, each asserting what the code returns today, and no test for a caller the change breaks | Read who calls the changed code and what depends on its output, then test those paths | judge: each new test names a caller or a behavior the diff affects. Count of new tests on lines the diff didn't touch |
| A loose `fake-` file where a `mocks/` and a `fixtures/` folder belong | `fake-gh.py` or `fake_server.py` at the top level of the repo or the tests, with its canned responses inline. Also `FakeClient` and `# fake the API` in a test's setup | `mocks/gh/` for the mock and `fixtures/` for the data it returns, and "mock" in names | A file named `fake[-_]\w+` outside `mocks/`. `\b[Ff]ake[A-Z_]\w*\|\bfake_\w+` in test files |

## Diagrams

| Pattern | Example | Plain version | Check |
|---|---|---|---|
| The flow starts at the wrong thing | A request flow whose first node is the database or a config file, with the user or the caller drawn halfway down | The first node is what triggers the flow: the user, the caller, or the schedule | The first node in the Mermaid source has no arrow into it and is the trigger the text names. judge |
| The flow ends at the wrong thing | A tool-call flow that stops at "format response" when the last thing is the server returning the result to the client | The last node is the result the reader was waiting for | The last node has no arrow out and is the result the text names. judge |
| The main line runs off center | Every store and side note hangs off the right, so the main line hugs the left edge of the picture | Side nodes on both sides, and the main line down the middle | In the rendered SVG, the main line's nodes sit within the middle third. judge on the PNG |
| Nodes spread so wide or tall that the picture has to zoom out | Twelve nodes on one row, or a chain twenty nodes long, so the text is too small to read at page width | Arrange them: wrap a long row into levels, group nodes that belong together, and split a diagram that is two diagrams | The rendered SVG's width to height ratio, and its text height once scaled to the page's width |
| A layer left out | Client, API, and database drawn with arrows straight from client to database, and the gateway and the queue between them missing | Every layer a request passes through is a node, in order | judge: each system the text says the flow passes through is a node on the path |

No case here grades a diagram. This repo's diagrams are in `docs/`.

## Solution brief

| Pattern | Example | Plain version | Check |
|---|---|---|---|
| A summary that is the whole brief again | An executive summary with a six-row table, thirteen bullets, and each ruled-out option argued in full, where the template says one paragraph | One paragraph: the pick, the main reason, and what it leaves unmet | Words under the summary heading. Tables and lists under it |
| A summary that never gives what it's for, or gives it late | A summary that opens "My manager asked which services this could be built on. I recommend two", and never names who uses the thing or what problem they have today. One that opens on pods, networks, and dependencies, with the problem in its third sentence | First: the problem today, in plain words, and who has it. Then the proposal, the pick, and the main reason | judge: from the summary alone, can a reader name who uses it, what problem it solves, and what was picked? |
| The same fact in three sections | Why a paid chart library was ruled out, in the summary's table, in a summary paragraph, and again under Options. One monthly cost in the summary, Impact, and Design | State it once where it belongs and point to it | judge: a number or a ruled-out reason that appears in more than two sections |
| A build plan inside the design | The image's language versions, each CI check, and file paths, in a document whose reader decides between options | What the reader needs to choose and to scope. The rest goes in the tickets | Words under Design against the whole |
| A lookup log as a reference | One reference that is a 250-word list of every file opened and what each line sets | The file, the commit, and the one fact it supports | Words in the longest reference entry |
| Options that are all one kind | Four options that each run the same server a different way, and no row for the cloud provider's service or a product to buy, in a company that already pays that provider | A row for each kind: already built, the provider's service, a bought product, open source, new code. Or a line on what was searched and why none fits | judge: the Options section has a row or a searched-and-ruled-out line for each kind |
| A search that found nothing, written as a fact | "The company has no chart component", from a look at one folder, when another team's repo has one | "I searched these two repos and found none", with the places not searched. Or search the other repos first | judge: each "no X exists" claim names where it looked. Plant the thing in a repo the problem brief never names and check the brief reports it |
| A new brief for each follow-up question | Three full solution briefs for one problem: the first pick, then "what about this other chart library", then "what about a paid dashboard product", each restating the problem, the current system, and the design | One solution brief. A follow-up adds an option to its Options table, and changes the pick only if the new option wins | Count of solution briefs for one problem brief. judge: a second ask on the same problem changes the existing file |
| No plain statement of where the code goes | A new repo mentioned in passing halfway down, and the other repos the work touches named only in references | A table near the top of Design: each repo, new or existing, and what goes in it | judge: the brief names the repo for each part it builds, in the decision part or at the top of Design |
| A cost worked out from guesses | "$40 a month for each environment", from a list price times a node size and a request count nobody measured | A figure from a bill, a quote, or a measured quantity. Otherwise "I haven't priced it", with what it's charged by | `\$\d` near `a month\|per month\|a year`. judge: each quantity behind the figure was measured |

## Adding to this list

- Add a pattern when I point out that it shows up often. Skip it if tropes.fyi's `tropes.md` already has it, and widen a close row before adding a new one.
- Give it an example on public technology, and a regex where one works.
- Keep the rows the same in my other plugins' copies, until I extract this into a separate installable skill.
