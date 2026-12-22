Tokens are a chunk of text that the LLM reads and write.
Context windows are the maximum number of tokens an LLM can use at once. They are like RAM in computers. When the context window is exhuasted, the api returns an error.
The responses were the same for all 3 iterations. 

### Token Usage per Email (3 Runs)

| Email (Sender) | Input Tokens | Run 1 Output | Run 2 Output | Run 3 Output | Avg Output | Avg Total |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Mike** | 447 | 246 | 216 | 234 | 232.0 | 679.0 |
| **Greg** | 697 | 355 | 314 | 289 | 319.3 | 1,016.3 |
| **Jenna** | 529 | 187 | 231 | 175 | 197.7 | 726.7 |
| **Sam** | 526 | 535 | 437 | 631 | 534.3 | 1,060.3 |
| **Tanya** | 489 | 254 | 287 | 278 | 273.0 | 762.0 |
| **Total (All 15 Runs)** | **8,064** | — | — | — | **4,669** *(total)* | **12,733** *(total)* |
