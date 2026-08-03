# Slide images

`PRESENTATION.md` references four RAG infographics by these **exact filenames**. Drop your
four "RAG from Scratch" images here with these names and they'll auto-place on slides 11–14:

| Save as | Slide | Content |
|---|---|---|
| `rag-1-indexing.png`     | Slide 11 | Part 1: Indexing (document → chunk → embed → vector DB) |
| `rag-2-retrieval.png`    | Slide 12 | Part 2: Retrieval (query → embed → search → chunks) |
| `rag-3-augmentation.png` | Slide 13 | Part 3: Augmentation (chunks + query → prompt) |
| `rag-4-generation.png`   | Slide 14 | Part 4: Generation (prompt → LLM → answer) |

Quick copy (rename your source files as needed):
```bash
cd examples/articles/trainings/slides/images
cp "/path/to/your/Part1_Indexing.png"     rag-1-indexing.png
cp "/path/to/your/Part2_Retrieval.png"    rag-2-retrieval.png
cp "/path/to/your/Part3_Augmentation.png" rag-3-augmentation.png
cp "/path/to/your/Part4_Generation.png"   rag-4-generation.png
```

PNG or JPG is fine (if JPG, update the extensions in `PRESENTATION.md` to match). Until the
files are here, the deck still builds — the four slides just show their bullet text with a
broken-image placeholder.
