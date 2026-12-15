
"use client";

import { useEffect, useId, useRef, useState } from "react";
import {
  uploadPDF,
  processYouTube,
  processTranscript,
  generateStudyOutputs,
  type UploadResponse,
  type GenerateResponse,
} from "@/lib/api";

type Data = Record<string, unknown>;

const resources = [
  {
    key: "explained_notes",
    title: "Explained Notes",
    icon: "📖",
    description: "Understand every concept",
  },
  {
    key: "flowcharts_and_diagrams",
    title: "Visual Learning",
    icon: "🔀",
    description: "Explore processes visually",
  },
  {
    key: "flashcards",
    title: "Flashcards",
    icon: "🗂️",
    description: "Practice active recall",
  },
  {
    key: "quick_revision_sheet",
    title: "Quick Revision",
    icon: "📝",
    description: "Review essential information",
  },
  {
    key: "important_topics_and_quick_test",
    title: "Quick Test",
    icon: "🎯",
    description: "Check your understanding",
  },
] as const;

type ResourceKey = (typeof resources)[number]["key"];

function record(value: unknown): Data {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Data)
    : {};
}

function array(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

function str(value: unknown): string {
  if (value === null || value === undefined) return "";

  if (typeof value === "string" || typeof value === "number") {
    return String(value);
  }

  return "";
}

function firstString(obj: Data, keys: string[]): string {
  for (const key of keys) {
    const value = str(obj[key]).trim();
    if (value) return value;
  }

  return "";
}

/**
 * Supports arrays, strings, and objects containing arrays of topics.
 * This makes the list tolerant of different backend response structures.
 */
function normalizeItems(value: unknown): unknown[] {
  if (Array.isArray(value)) return value;

  if (typeof value === "string" && value.trim()) {
    return [value];
  }

  const obj = record(value);

  const possibleArrays = [
    "items",
    "topics",
    "important_topics",
    "key_topics",
    "key_points",
    "concepts",
    "definitions",
    "facts",
    "data",
  ];

  for (const key of possibleArrays) {
    if (Array.isArray(obj[key])) {
      return array(obj[key]);
    }
  }

  if (Object.keys(obj).length > 0) {
    return Object.entries(obj).map(([key, item]) => {
      if (typeof item === "string" || typeof item === "number") {
        return { title: key, description: String(item) };
      }

      if (item && typeof item === "object" && !Array.isArray(item)) {
        const nested = record(item);

        return {
          title: firstString(nested, [
            "title",
            "topic",
            "name",
            "term",
            "heading",
          ]) || key,
          description: firstString(nested, [
            "description",
            "explanation",
            "meaning",
            "details",
            "importance",
          ]),
        };
      }

      return { title: key, description: "" };
    });
  }

  return [];
}

function FieldList({ value }: { value: unknown }) {
  const items = normalizeItems(value);

  if (!items.length) {
    return (
      <p className="text-sm text-slate-400">
        No items provided in this section.
      </p>
    );
  }

  return (
    <div className="space-y-2">
      {items.map((item, i) => {
        const obj = record(item);

        const label =
          typeof item === "string" || typeof item === "number"
            ? str(item)
            : firstString(obj, [
                "topic",
                "topic_name",
                "concept",
                "term",
                "name",
                "title",
                "heading",
                "definition",
                "key",
                "label",
              ]);

        const description = firstString(obj, [
          "description",
          "explanation",
          "meaning",
          "details",
          "importance",
          "why_important",
          "summary",
        ]);

        const fallback =
          label ||
          (Object.keys(obj).length === 0 ? "" : JSON.stringify(obj));

        return (
          <div
            key={i}
            className="flex gap-3 rounded-xl bg-slate-50 p-4"
          >
            <span className="mt-0.5 text-indigo-500">✦</span>

            <div className="min-w-0">
              {fallback && (
                <p className="break-words text-sm font-semibold text-slate-800">
                  {fallback}
                </p>
              )}

              {description && (
                <p className="mt-1 text-sm leading-6 text-slate-600">
                  {description}
                </p>
              )}

              {!fallback && !description && (
                <p className="text-sm text-slate-600">
                  {str(item) || "Topic information"}
                </p>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}

function NotesView({ value }: { value: unknown }) {
  const data = record(value);
  const sections = array(data.sections);

  return (
    <div className="space-y-7">
      {str(data.introduction) && (
        <div className="rounded-2xl bg-indigo-50 p-5">
          <p className="mb-2 text-xs font-bold uppercase tracking-wider text-indigo-600">
            Introduction
          </p>
          <p className="text-sm leading-7 text-slate-700">
            {str(data.introduction)}
          </p>
        </div>
      )}

      {sections.map((section, i) => {
        const item = record(section);

        return (
          <article key={i} className="space-y-3">
            <div className="flex items-center gap-3">
              <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-indigo-100 text-sm font-bold text-indigo-700">
                {i + 1}
              </span>

              <h3 className="text-lg font-bold text-slate-900">
                {str(item.heading) || `Concept ${i + 1}`}
              </h3>
            </div>

            {str(item.explanation) && (
              <p className="pl-11 text-sm leading-7 text-slate-600">
                {str(item.explanation)}
              </p>
            )}

            {normalizeItems(item.key_points).length > 0 && (
              <div className="ml-11 rounded-xl border border-slate-100 p-4">
                <p className="mb-3 text-xs font-bold uppercase tracking-wide text-slate-400">
                  Key points
                </p>

                <ul className="space-y-2">
                  {normalizeItems(item.key_points).map((point, j) => (
                    <li
                      key={j}
                      className="flex gap-2 text-sm leading-6 text-slate-700"
                    >
                      <span className="text-indigo-500">•</span>
                      {typeof point === "string"
                        ? point
                        : firstString(record(point), [
                            "text",
                            "point",
                            "description",
                            "title",
                            "name",
                          ]) || JSON.stringify(point)}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {array(item.source_pages).length > 0 && (
              <p className="pl-11 text-xs text-slate-400">
                Source pages: {array(item.source_pages).map(str).join(", ")}
              </p>
            )}
          </article>
        );
      })}

      {str(data.conclusion) && (
        <div className="rounded-2xl border border-emerald-100 bg-emerald-50 p-5">
          <p className="mb-2 text-xs font-bold uppercase tracking-wide text-emerald-700">
            Conclusion
          </p>
          <p className="text-sm leading-7 text-slate-700">
            {str(data.conclusion)}
          </p>
        </div>
      )}

      {!str(data.introduction) && sections.length === 0 && !str(data.conclusion) && (
        <p className="text-sm text-slate-400">
          No explained notes were found in this response.
        </p>
      )}
    </div>
  );
}

/**
 * Renders Mermaid source as an actual SVG diagram.
 */
function MermaidDiagram({ code }: { code: string }) {
  const containerRef = useRef<HTMLDivElement>(null);
  const diagramId = useId().replace(/[^a-zA-Z0-9_-]/g, "");
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;

    async function renderDiagram() {
      try {
        const mermaid = (await import("mermaid")).default;

        mermaid.initialize({
          startOnLoad: false,
          theme: "default",
          securityLevel: "strict",
          flowchart: {
            useMaxWidth: true,
            htmlLabels: true,
            curve: "basis",
          },
        });

        const cleanCode = code
          .replace(/^\s*```(?:mermaid)?\s*/i, "")
          .replace(/\s*```\s*$/i, "")
          .replace(/\\r\\n/g, "\n")
          .replace(/\\n/g, "\n")
          .replace(/\\r/g, "\n")
          .trim();

        if (!cleanCode) {
          throw new Error("Empty diagram source");
        }

        const { svg } = await mermaid.render(
          `mindkoto-diagram-${diagramId}`,
          cleanCode
        );

        if (!cancelled && containerRef.current) {
          containerRef.current.innerHTML = svg;
          setError("");
        }
      } catch (err) {
        console.error("MindKoto Mermaid rendering error:", err);

        if (!cancelled) {
          setError(
            "This diagram could not be rendered. You can still view its source below."
          );
        }
      }
    }

    renderDiagram();

    return () => {
      cancelled = true;
    };
  }, [code, diagramId]);

  return (
    <div className="space-y-3">
      {error && (
        <p className="rounded-lg bg-amber-50 p-3 text-sm text-amber-700">
          {error}
        </p>
      )}

      <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white p-4">
        <div
          ref={containerRef}
          className="flex min-h-40 min-w-full justify-center [&_svg]:h-auto [&_svg]:max-w-full"
        />
      </div>
    </div>
  );
}

function FlowchartView({ value }: { value: unknown }) {
  const data = record(value);

  const code = firstString(data, [
    "mermaid_code",
    "diagram_code",
    "code",
    "mermaid",
    "diagram",
  ]);

  return (
    <div className="space-y-4">
      {str(data.description) && (
        <p className="text-sm leading-7 text-slate-600">
          {str(data.description)}
        </p>
      )}

      {code ? (
        <>
          <MermaidDiagram code={code} />

          <details className="rounded-xl border border-slate-200 p-4">
            <summary className="cursor-pointer text-sm font-semibold text-slate-600">
              View diagram source
            </summary>

            <pre className="mt-3 overflow-x-auto whitespace-pre-wrap text-xs leading-6 text-slate-600">
              {code}
            </pre>
          </details>
        </>
      ) : (
        <p className="text-sm text-slate-400">
          No diagram was generated.
        </p>
      )}
    </div>
  );
}

function FlashcardsView({ value }: { value: unknown }) {
  const cards = array(value);
  const [current, setCurrent] = useState(0);
  const [revealed, setRevealed] = useState(false);

  if (!cards.length) {
    return (
      <p className="text-sm text-slate-400">
        No flashcards available.
      </p>
    );
  }

  const safeCurrent = Math.min(current, cards.length - 1);
  const card = record(cards[safeCurrent]);

  const question = firstString(card, ["question", "front", "term"]);
  const answer = firstString(card, ["answer", "back", "definition"]);

  function move(next: number) {
    setCurrent(next);
    setRevealed(false);
  }

  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <div className="flex items-center justify-between text-sm">
        <span className="font-semibold text-slate-700">
          Your flashcards
        </span>
        <span className="text-slate-400">
          {safeCurrent + 1} of {cards.length}
        </span>
      </div>

      <button
        onClick={() => setRevealed(!revealed)}
        className="flex min-h-64 w-full flex-col items-center justify-center rounded-3xl border border-indigo-100 bg-gradient-to-br from-indigo-50 to-white p-8 text-center shadow-sm transition hover:shadow-md"
      >
        <span className="mb-5 text-xs font-bold uppercase tracking-widest text-indigo-500">
          {revealed ? "Answer" : "Question · Tap to reveal"}
        </span>

        <span className="text-xl font-semibold leading-8 text-slate-800">
          {(revealed ? answer : question) || "No card content available."}
        </span>

        <span className="mt-8 text-xs text-slate-400">
          Click to {revealed ? "see question" : "reveal answer"}
        </span>
      </button>

      <div className="flex items-center justify-between gap-3">
        <button
          disabled={safeCurrent === 0}
          onClick={() => move(safeCurrent - 1)}
          className="rounded-xl border border-slate-200 px-5 py-3 text-sm font-semibold disabled:opacity-30"
        >
          ← Previous
        </button>

        <button
          onClick={() => setRevealed(!revealed)}
          className="rounded-xl bg-indigo-50 px-5 py-3 text-sm font-semibold text-indigo-700"
        >
          {revealed ? "Show question" : "Reveal answer"}
        </button>

        <button
          disabled={safeCurrent === cards.length - 1}
          onClick={() => move(safeCurrent + 1)}
          className="rounded-xl bg-slate-900 px-5 py-3 text-sm font-semibold text-white disabled:opacity-30"
        >
          Next →
        </button>
      </div>
    </div>
  );
}

function RevisionView({ value }: { value: unknown }) {
  const data = record(value);

  const sections = [
    { key: "definitions", title: "Important definitions", icon: "📚" },
    { key: "important_facts", title: "Facts to remember", icon: "💡" },
    { key: "formulas", title: "Formulas", icon: "∑" },
    { key: "exam_tips", title: "Exam tips", icon: "🎓" },
  ];

  return (
    <div className="space-y-6">
      {str(data.summary) && (
        <div className="rounded-2xl bg-indigo-50 p-5">
          <p className="mb-2 text-xs font-bold uppercase tracking-wide text-indigo-600">
            At a glance
          </p>
          <p className="text-sm leading-7 text-slate-700">
            {str(data.summary)}
          </p>
        </div>
      )}

      <div className="grid gap-5 md:grid-cols-2">
        {sections.map((section) => (
          <div
            key={section.key}
            className="rounded-2xl border border-slate-100 p-5"
          >
            <h4 className="mb-4 font-bold text-slate-800">
              {section.icon} {section.title}
            </h4>

            <FieldList value={data[section.key]} />
          </div>
        ))}
      </div>
    </div>
  );
}

function QuizView({ value }: { value: unknown }) {
  const data = record(value);

  const quickTest = record(data.quick_test);

  const questions = array(
    Array.isArray(data.quick_test)
      ? data.quick_test
      : data.questions ||
          data.mcqs ||
          data.test_questions ||
          quickTest.questions ||
          quickTest.mcqs
  );

  const importantTopics =
    data.important_topics ||
    data.key_topics ||
    data.topics ||
    data.important_concepts;

  const [answers, setAnswers] = useState<Record<number, string>>({});
  const [submitted, setSubmitted] = useState(false);

  if (!questions.length) {
    return (
      <div className="space-y-5">
        <div>
          <h4 className="mb-3 font-bold text-slate-900">
            Important topics to focus on
          </h4>
          <FieldList value={importantTopics} />
        </div>

        <p className="text-sm text-slate-400">
          No quiz questions were found in this response.
        </p>
      </div>
    );
  }

  const score = questions.reduce<number>((total, question, i) => {
    const item = record(question);
    const correct = firstString(item, [
      "correct_answer",
      "answer",
      "correct_option",
    ])
      .trim()
      .toLowerCase();

    const selected = (answers[i] || "").trim().toLowerCase();

    const isCorrect =
      selected === correct ||
      selected.startsWith(correct + ".") ||
      selected.startsWith(correct + ")");

    return total + (selected && correct && isCorrect ? 1 : 0);
  }, 0);

  return (
    <div className="space-y-6">
      {normalizeItems(importantTopics).length > 0 && (
        <div className="rounded-2xl bg-indigo-50 p-5">
          <h4 className="mb-3 font-bold text-indigo-900">
            Important topics to focus on
          </h4>

          <FieldList value={importantTopics} />
        </div>
      )}

      <div className="flex items-center justify-between">
        <h4 className="font-bold text-slate-900">
          Test your knowledge
        </h4>

        <span className="text-sm text-slate-400">
          {questions.length} questions
        </span>
      </div>

      {questions.map((question, i) => {
        const item = record(question);
        const options = array(item.options);

        const correct = firstString(item, [
          "correct_answer",
          "answer",
          "correct_option",
        ])
          .trim()
          .toLowerCase();

        return (
          <div
            key={i}
            className="rounded-2xl border border-slate-200 p-5"
          >
            <p className="mb-4 text-sm font-bold leading-6 text-slate-800">
              <span className="mr-2 text-indigo-600">
                {i + 1}.
              </span>

              {firstString(item, ["question", "prompt"]) ||
                "Question text unavailable."}
            </p>

            <div className="space-y-2">
              {options.map((option, j) => {
                const optionText =
                  typeof option === "string" ||
                  typeof option === "number"
                    ? str(option)
                    : firstString(record(option), [
                        "text",
                        "label",
                        "option",
                        "value",
                      ]);

                const selected = answers[i] === optionText;

                const normalizedOption = optionText
                  .trim()
                  .toLowerCase();

                const isCorrect =
                  submitted &&
                  Boolean(correct) &&
                  (normalizedOption === correct ||
                    normalizedOption.startsWith(correct + ".") ||
                    normalizedOption.startsWith(correct + ")"));

                return (
                  <button
                    key={j}
                    disabled={submitted}
                    onClick={() =>
                      setAnswers((prev) => ({
                        ...prev,
                        [i]: optionText,
                      }))
                    }
                    className={`w-full rounded-xl border p-3 text-left text-sm transition ${
                      isCorrect
                        ? "border-emerald-300 bg-emerald-50 text-emerald-800"
                        : selected
                          ? "border-indigo-300 bg-indigo-50 text-indigo-800"
                          : "border-slate-100 bg-slate-50 text-slate-700 hover:border-indigo-200"
                    }`}
                  >
                    {optionText}
                    {isCorrect && " ✓"}
                  </button>
                );
              })}
            </div>

            {submitted && (
              <div className="mt-4 rounded-xl bg-slate-50 p-4 text-sm leading-6 text-slate-600">
                <strong className="text-slate-800">
                  Explanation:{" "}
                </strong>

                {firstString(item, [
                  "explanation",
                  "reason",
                  "description",
                ]) ||
                  `Correct answer: ${firstString(item, [
                    "correct_answer",
                    "answer",
                    "correct_option",
                  ]) || "Not provided"}`}
              </div>
            )}
          </div>
        );
      })}

      {!submitted ? (
        <button
          disabled={Object.keys(answers).length !== questions.length}
          onClick={() => setSubmitted(true)}
          className="w-full rounded-xl bg-indigo-600 px-5 py-4 text-sm font-bold text-white disabled:opacity-40"
        >
          Submit answers
        </button>
      ) : (
        <div className="rounded-2xl bg-emerald-50 p-6 text-center">
          <p className="text-sm font-semibold text-emerald-700">
            Your result
          </p>

          <p className="mt-2 text-4xl font-bold text-emerald-800">
            {score}/{questions.length}
          </p>

          <p className="mt-2 text-sm text-emerald-700">
            Quiz completed
          </p>

          <button
            onClick={() => {
              setAnswers({});
              setSubmitted(false);
            }}
            className="mt-4 rounded-xl bg-white px-5 py-3 text-sm font-semibold text-emerald-800"
          >
            Try again
          </button>
        </div>
      )}
    </div>
  );
}

function ResourceContent({
  resource,
  value,
}: {
  resource: ResourceKey;
  value: unknown;
}) {
  switch (resource) {
    case "explained_notes":
      return <NotesView value={value} />;

    case "flowcharts_and_diagrams":
      return <FlowchartView value={value} />;

    case "flashcards":
      return <FlashcardsView value={value} />;

    case "quick_revision_sheet":
      return <RevisionView value={value} />;

    case "important_topics_and_quick_test":
      return <QuizView value={value} />;

    default:
      return null;
  }
}

export default function Home() {
  const [file, setFile] = useState<File | null>(null);
  const [upload, setUpload] = useState<UploadResponse | null>(null);
  const [sourceType, setSourceType] = useState<"pdf" | "youtube" | "transcript">("pdf");
  const [youtubeUrl, setYoutubeUrl] = useState("");
  const [transcriptText, setTranscriptText] = useState("");
  const [result, setResult] = useState<GenerateResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [selectedLanguage, setSelectedLanguage] = useState("English");
  const [customLanguage, setCustomLanguage] = useState("");
  const [error, setError] = useState("");
  const [activeResource, setActiveResource] =
    useState<ResourceKey>("explained_notes");

  async function handleUpload() {
    if (sourceType === "youtube" && !youtubeUrl.trim()) {
      setError("Enter a YouTube video URL first.");
      return;
    }
    if (sourceType === "transcript" && !youtubeUrl.trim()) {
      setError("Enter the YouTube video URL for this transcript.");
      return;
    }
    if (sourceType === "transcript" && !transcriptText.trim()) {
      setError("Paste the video transcript first.");
      return;
    }
    if (sourceType === "pdf" && !file) {
      setError("Please select a PDF first.");
      return;
    }
    if (sourceType === "pdf" && file &&
      file.type !== "application/pdf" && !file.name.toLowerCase().endsWith(".pdf")) {
      setError("Only PDF files are supported.");
      return;
    }

    const maxPdfSizeMb = Number(process.env.NEXT_PUBLIC_MAX_PDF_SIZE_MB ?? "20");
    if (sourceType === "pdf" && file && file.size > maxPdfSizeMb * 1024 * 1024) {
      setError(`PDF size cannot exceed ${maxPdfSizeMb} MB.`);
      return;
    }

    setLoading(true);
    setError("");
    setUpload(null);
    setResult(null);

    try {
      const response = sourceType === "youtube"
        ? await processYouTube(youtubeUrl.trim())
        : sourceType === "transcript"
          ? await processTranscript(youtubeUrl.trim(), transcriptText.trim())
          : await uploadPDF(file!);
      setUpload(response);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Upload failed."
      );
    } finally {
      setLoading(false);
    }
  }

  async function handleGenerate() {
    if (!upload) return;

    setGenerating(true);
    setError("");

    try {
      const language = selectedLanguage === "Other"
        ? customLanguage.trim()
        : selectedLanguage;
      if (!language) {
        setError("Enter the language for your study resources.");
        setGenerating(false);
        return;
      }
      const response = await generateStudyOutputs(upload.source_id, language);

      console.log("MINDKOTO GENERATED OUTPUT:", response);

      setResult(response);
      setActiveResource("explained_notes");
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Generation failed."
      );
    } finally {
      setGenerating(false);
    }
  }

  return (
    <main className="min-h-screen bg-[#f7f8fc] text-slate-900">
      <div className="flex min-h-screen">
        <aside className="hidden w-64 shrink-0 flex-col border-r border-slate-200 bg-white p-6 md:flex">
          <div>
            <h1 className="text-2xl font-extrabold tracking-tight text-indigo-600">
              MindKoto<span className="text-slate-900">.</span>
            </h1>

            <p className="mt-1 text-xs text-slate-400">
              Your personal learning space
            </p>
          </div>

          <nav className="mt-12 space-y-2 text-sm">
            <div className="rounded-xl bg-indigo-50 px-4 py-3 font-semibold text-indigo-700">
              ▦ Dashboard
            </div>

            <div className="rounded-xl px-4 py-3 text-slate-400">
              ◈ My Library
            </div>

            <div className="rounded-xl px-4 py-3 text-slate-400">
              ◷ Study History
            </div>

            <div className="rounded-xl px-4 py-3 text-slate-400">
              ⚙ Settings
            </div>
          </nav>

          <div className="mt-auto rounded-2xl bg-slate-50 p-4">
            <p className="text-sm font-bold">Learn smarter.</p>

            <p className="mt-2 text-xs leading-5 text-slate-500">
              Turn your learning material into resources that help you
              understand and remember.
            </p>
          </div>
        </aside>

        <section className="min-w-0 flex-1 px-5 py-7 sm:px-8 lg:px-12">
          <header className="mb-10 flex items-center justify-between">
            <div>
              <p className="text-xs text-slate-400">
                Your workspace / Dashboard
              </p>

              <h2 className="mt-1 text-xl font-bold">
                Dashboard
              </h2>
            </div>

            <div className="rounded-full border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-600">
              My Workspace
            </div>
          </header>

          <div className="mb-9">
            <p className="text-xs font-bold tracking-widest text-indigo-600">
              WELCOME TO MINDKOTO
            </p>

            <h2 className="mt-3 max-w-2xl text-3xl font-extrabold tracking-tight sm:text-4xl">
              Learn anything.{" "}
              <span className="text-indigo-600">
                Understand everything.
              </span>
            </h2>

            <p className="mt-4 max-w-2xl text-sm leading-7 text-slate-500">
              Transform your study material into clear notes, visual
              explanations, flashcards, revision sheets and practice
              tests.
            </p>
          </div>

          <div className="mb-10 rounded-3xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
            <div className="mb-6">
              <h3 className="text-lg font-bold">
                Create your study workspace
              </h3>

              <p className="mt-1 text-sm text-slate-500">
                Choose a PDF or YouTube video and let MindKoto prepare your study resources.
              </p>
            </div>

            <div className="mb-5 flex flex-wrap gap-2" role="group" aria-label="Source type">
              {(["pdf", "youtube", "transcript"] as const).map((type) => (
                <button key={type} type="button" onClick={() => {
                  setSourceType(type); setUpload(null); setResult(null); setError("");
                }} aria-pressed={sourceType === type}
                  className={`rounded-xl px-4 py-2 text-sm font-semibold ${sourceType === type ? "bg-indigo-600 text-white" : "border border-slate-200 text-slate-600"}`}>
                  {type === "pdf" ? "PDF Upload" : type === "youtube" ? "YouTube Link" : "Paste Transcript"}
                </button>
              ))}
            </div>

            {sourceType === "pdf" ? <label className="flex min-h-44 cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-indigo-200 bg-indigo-50/40 p-6 text-center transition hover:border-indigo-400 hover:bg-indigo-50">
              <span className="text-3xl">↑</span>

              <span className="mt-3 text-sm font-bold text-slate-800">
                {file ? file.name : "Choose your PDF document"}
              </span>

              <span className="mt-2 text-xs text-slate-400">
                PDF format · Maximum {process.env.NEXT_PUBLIC_MAX_PDF_SIZE_MB ?? "20"} MB
              </span>

              <input
                type="file"
                accept=".pdf,application/pdf"
                className="hidden"
                onChange={(event) => {
                  setFile(event.target.files?.[0] || null);
                  setUpload(null);
                  setResult(null);
                  setError("");
                }}
              />
            </label> : sourceType === "youtube" ? <div className="rounded-2xl border border-slate-200 bg-slate-50 p-5">
              <label htmlFor="youtube-url" className="mb-2 block text-sm font-semibold text-slate-700">YouTube video URL</label>
              <input id="youtube-url" type="url" value={youtubeUrl} onChange={(event) => {
                setYoutubeUrl(event.target.value); setUpload(null); setResult(null); setError("");
              }} placeholder="https://www.youtube.com/watch?v=..."
                className="w-full rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm outline-none focus:border-indigo-400" />
              <p className="mt-2 text-xs text-slate-500">MindKoto reads captions when YouTube permits access; it does not download the video.</p>
              <p className="mt-1 text-xs text-slate-500">If automatic transcript access is blocked, use Paste Transcript.</p>
            </div> : <div className="space-y-3 rounded-2xl border border-slate-200 bg-slate-50 p-5">
              <div>
                <label htmlFor="transcript-video-url" className="mb-2 block text-sm font-semibold text-slate-700">YouTube video URL</label>
                <input id="transcript-video-url" type="url" value={youtubeUrl} onChange={(event) => {
                  setYoutubeUrl(event.target.value); setUpload(null); setResult(null); setError("");
                }} placeholder="https://www.youtube.com/watch?v=..."
                  className="w-full rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm outline-none focus:border-indigo-400" />
              </div>
              <div>
                <label htmlFor="transcript-text" className="mb-2 block text-sm font-semibold text-slate-700">Video transcript</label>
                <textarea id="transcript-text" value={transcriptText} onChange={(event) => {
                  setTranscriptText(event.target.value); setUpload(null); setResult(null); setError("");
                }} rows={8} maxLength={150000} placeholder="Paste transcript text you are allowed to use"
                  className="w-full resize-y rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm outline-none focus:border-indigo-400" />
                <p className="mt-2 text-xs text-slate-500">Open YouTube’s transcript panel, copy the transcript, then paste it here. MindKoto will index the text without fetching or downloading the video.</p>
              </div>
            </div>}

            <div className="mt-5 grid gap-2 sm:max-w-sm">
              <label htmlFor="output-language" className="text-sm font-semibold text-slate-700">Study resource language</label>
              <select id="output-language" value={selectedLanguage} onChange={(event) => setSelectedLanguage(event.target.value)}
                className="rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm">
                {["English", "Hinglish", "Hindi", "Bengali", "Spanish", "French", "German", "Other"].map((language) => <option key={language}>{language}</option>)}
              </select>
              {selectedLanguage === "Other" && <input value={customLanguage} onChange={(event) => setCustomLanguage(event.target.value)} placeholder="Enter a language" aria-label="Other language" className="rounded-xl border border-slate-200 px-4 py-3 text-sm" />}
            </div>

            <div className="mt-5 flex flex-wrap gap-3">
              <button
                onClick={handleUpload}
                disabled={(sourceType === "pdf" ? !file : sourceType === "transcript" ? !youtubeUrl.trim() || !transcriptText.trim() : !youtubeUrl.trim()) || loading || generating}
                className="rounded-xl bg-indigo-600 px-6 py-3 text-sm font-semibold text-white transition hover:bg-indigo-700 disabled:opacity-40"
              >
                {loading ? (sourceType === "pdf" ? "Processing PDF..." : "Processing video...") : (sourceType === "pdf" ? "Upload PDF" : sourceType === "transcript" ? "Process Transcript" : "Process Video")}
              </button>

              {upload && (
                <button
                  onClick={handleGenerate}
                  disabled={generating}
                  className="rounded-xl bg-slate-900 px-6 py-3 text-sm font-semibold text-white transition hover:bg-slate-700 disabled:opacity-40"
                >
                  {generating
                    ? "Generating resources..."
                    : "✦ Generate study resources"}
                </button>
              )}
            </div>

            {error && (
              <p className="mt-4 rounded-xl bg-red-50 p-4 text-sm text-red-600">
                {error}
              </p>
            )}

            {upload && (
              <div className="mt-5 rounded-xl border border-emerald-100 bg-emerald-50 p-4">
                <p className="text-sm font-bold text-emerald-800">
                  {upload.source_type?.startsWith("youtube") ? "Video transcript processed successfully" : "PDF processed successfully"}
                </p>

                <p className="mt-1 text-xs text-emerald-700">
                  {upload.source_type?.startsWith("youtube") ? upload.video_title : `${upload.filename} · ${upload.total_pages} pages`} ·{" "}
                  {upload.stored_chunks} chunks indexed
                </p>
              </div>
            )}
          </div>

          <section className="mb-10">
            <div className="mb-5">
              <h3 className="text-lg font-bold">
                Your learning toolkit
              </h3>

              <p className="mt-1 text-sm text-slate-500">
                Everything you need to learn, revise and practice.
              </p>
            </div>

            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
              {resources.map((item) => (
                <div
                  key={item.key}
                  className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm"
                >
                  <span className="text-2xl">{item.icon}</span>

                  <h4 className="mt-3 text-sm font-bold">
                    {item.title}
                  </h4>

                  <p className="mt-1 text-xs leading-5 text-slate-500">
                    {item.description}
                  </p>
                </div>
              ))}
            </div>
          </section>

          {result && (
            <section className="space-y-5 pb-12">
              <div>
                <p className="text-xs font-bold tracking-widest text-emerald-600">
                  YOUR STUDY SPACE IS READY
                </p>

                <h3 className="mt-2 text-2xl font-extrabold">
                  Explore your resources
                </h3>

                <p className="mt-2 text-sm text-slate-500">
                  {result.message}
                </p>
              </div>

              <div className="flex gap-2 overflow-x-auto border-b border-slate-200 pb-2">
                {resources.map((item) => (
                  <button
                    key={item.key}
                    onClick={() => setActiveResource(item.key)}
                    className={`shrink-0 rounded-xl px-4 py-3 text-sm font-semibold transition ${
                      activeResource === item.key
                        ? "bg-indigo-600 text-white shadow-sm"
                        : "bg-white text-slate-500 hover:bg-indigo-50 hover:text-indigo-700"
                    }`}
                  >
                    {item.icon} {item.title}
                  </button>
                ))}
              </div>

              <div className="min-h-80 rounded-3xl border border-slate-200 bg-white p-5 shadow-sm sm:p-8">
                {resources
                  .filter((item) => item.key === activeResource)
                  .map((item) => (
                    <div key={item.key}>
                      <div className="mb-7 border-b border-slate-100 pb-5">
                        <div className="flex items-center gap-3">
                          <span className="text-2xl">
                            {item.icon}
                          </span>

                          <div>
                            <h4 className="text-xl font-bold">
                              {item.title}
                            </h4>

                            <p className="mt-1 text-xs text-slate-400">
                              {item.description}
                            </p>
                          </div>
                        </div>
                      </div>

                      <ResourceContent
                        resource={item.key}
                        value={result.outputs[item.key]}
                      />
                    </div>
                  ))}
              </div>
            </section>
          )}
        </section>
      </div>
    </main>
  );
}
