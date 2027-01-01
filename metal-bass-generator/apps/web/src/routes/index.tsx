import { createFileRoute, redirect } from "@tanstack/react-router";
import { useEffect, useState } from "react";

import { unwrap } from "@/api/unwrap";
import {
  bassCreateJob,
  bassGetJob,
  bassListTunings,
  bassUpdateJob,
} from "@/api/generated/sdk.gen";
import type {
  BassNote,
  BassResult,
  JobResponse,
  Tuning,
} from "@/api/generated/types.gen";

const message = (error: unknown): string =>
  error instanceof Error ? error.message : "Что-то пошло не так";

const Home = () => {
  const [file, setFile] = useState<File | null>(null);
  const [job, setJob] = useState<JobResponse | null>(null);
  const [draft, setDraft] = useState<BassResult | null>(null);
  const [tunings, setTunings] = useState<Tuning[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    void unwrap(bassListTunings({ throwOnError: true }))
      .then(setTunings)
      .catch((reason: unknown) => setError(message(reason)));
  }, []);

  useEffect(() => {
    if (job?.result) {
      setDraft(job.result);
    }
  }, [job]);

  useEffect(() => {
    if (!job || !["pending", "processing"].includes(job.status)) {
      return;
    }
    let cancelled = false;
    const timer = window.setTimeout(() => {
      void unwrap(
        bassGetJob({ path: { job_id: job.id }, throwOnError: true }),
      )
        .then((next) => {
          if (!cancelled) {
            setJob(next);
          }
        })
        .catch((reason: unknown) => {
          if (!cancelled) {
            setError(message(reason));
          }
        });
    }, 2000);
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [job]);

  const create = async () => {
    if (!file) {
      setError("Выберите MP3 или WAV файл");
      return;
    }
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const created = await unwrap(
        bassCreateJob({ body: { file }, throwOnError: true }),
      );
      setJob(created);
    } catch (reason) {
      setError(message(reason));
    } finally {
      setBusy(false);
    }
  };

  const updateNote = (id: string, patch: Partial<BassNote>) => {
    setDraft((current) =>
      current
        ? {
            ...current,
            notes: current.notes.map((note) =>
              note.id === id ? { ...note, ...patch } : note,
            ),
          }
        : current,
    );
  };

  const addNote = () => {
    setDraft((current) =>
      current
        ? {
            ...current,
            notes: [
              ...current.notes,
              {
                id: `n${Date.now()}`,
                start_beat: 0,
                duration_beats: 0.5,
                midi: 28,
                velocity: 96,
                string: 4,
                fret: 0,
              },
            ],
          }
        : current,
    );
  };

  const save = async () => {
    if (!job || !draft) {
      return;
    }
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const updated = await unwrap(
        bassUpdateJob({
          path: { job_id: job.id },
          body: draft,
          throwOnError: true,
        }),
      );
      setJob(updated);
      setNotice("Партия сохранена");
    } catch (reason) {
      setError(message(reason));
    } finally {
      setBusy(false);
    }
  };

  const download = async (kind: "midi" | "musicxml") => {
    if (!job) {
      return;
    }
    setError(null);
    try {
      const response = await fetch(`/api/bass/jobs/${job.id}/${kind}`);
      if (!response.ok) {
        throw new Error("Не удалось скачать файл");
      }
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = kind === "midi" ? "bas.mid" : "bas.musicxml";
      link.click();
      URL.revokeObjectURL(url);
    } catch (reason) {
      setError(message(reason));
    }
  };

  return (
    <main className="mx-auto flex min-h-full max-w-6xl flex-col gap-6 p-6 text-zinc-100">
      <header>
        <p className="text-sm uppercase tracking-widest text-red-400">Metal Bass Generator</p>
        <h1 className="mt-2 text-3xl font-bold">Генератор бас-партий для метала</h1>
        <p className="mt-2 max-w-3xl text-zinc-400">
          Загрузите песню, проверьте сгенерированный рифф и строй, отредактируйте ноты и скачайте
          MIDI или табулатуру в MusicXML.
        </p>
      </header>

      <section className="rounded-lg border border-zinc-700 bg-zinc-900 p-4">
        <label className="block text-sm font-medium" htmlFor="song">
          Аудиофайл
        </label>
        <input
          id="song"
          type="file"
          accept=".mp3,.wav,audio/mpeg,audio/wav"
          className="mt-2 block w-full text-sm"
          onChange={(event) => setFile(event.target.files?.[0] ?? null)}
        />
        <button
          type="button"
          className="mt-4 rounded bg-red-600 px-4 py-2 font-medium hover:bg-red-500 disabled:opacity-50"
          disabled={busy || !file}
          onClick={() => void create()}
        >
          {busy ? "Обработка…" : "Создать бас-партию"}
        </button>
      </section>

      {error && <p className="rounded border border-red-700 bg-red-950 p-3 text-red-200">{error}</p>}
      {notice && <p className="rounded border border-green-700 bg-green-950 p-3 text-green-200">{notice}</p>}

      {job && (
        <section className="rounded-lg border border-zinc-700 bg-zinc-900 p-4">
          <h2 className="text-xl font-semibold">Задание {job.id}</h2>
          <p className="mt-1 text-zinc-400">Файл: {job.filename}</p>
          <p className="mt-1">Статус: {job.status}</p>
          {job.error && <p className="mt-2 text-red-300">{job.error}</p>}
          {["pending", "processing"].includes(job.status) && (
            <p className="mt-3 animate-pulse text-zinc-300">Анализируем аудио и генерируем рифф…</p>
          )}
        </section>
      )}

      {draft && job?.status === "ready" && (
        <section className="flex flex-col gap-4 rounded-lg border border-zinc-700 bg-zinc-900 p-4">
          <div className="flex flex-wrap gap-4 text-sm text-zinc-300">
            <span>Тempo: {draft.bpm}</span>
            <span>Тональность: {draft.key_label}</span>
            <span>Длительность: {draft.features.duration_seconds} с</span>
            <span>Нот: {draft.notes.length}</span>
          </div>

          <label className="block text-sm font-medium">
            Строй
            <select
              className="mt-1 block rounded border border-zinc-600 bg-zinc-800 p-2"
              value={draft.tuning.id}
              onChange={(event) => {
                const tuning = tunings.find((item) => item.id === event.target.value);
                if (tuning && draft) {
                  setDraft({ ...draft, tuning });
                }
              }}
            >
              {tunings.map((tuning) => (
                <option key={tuning.id} value={tuning.id}>
                  {tuning.name}
                </option>
              ))}
            </select>
          </label>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="text-zinc-400">
                <tr>
                  <th>Старт (доля)</th>
                  <th>Длительность</th>
                  <th>MIDI</th>
                  <th>Струна</th>
                  <th>Лад</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {draft.notes.map((note) => (
                  <tr key={note.id} className="border-t border-zinc-800">
                    <td className="p-1">
                      <input
                        type="number"
                        step="0.5"
                        className="w-24 rounded border border-zinc-700 bg-zinc-800 p-1"
                        value={note.start_beat}
                        onChange={(event) =>
                          updateNote(note.id, { start_beat: Number(event.target.value) })
                        }
                      />
                    </td>
                    <td className="p-1">
                      <input
                        type="number"
                        step="0.25"
                        className="w-24 rounded border border-zinc-700 bg-zinc-800 p-1"
                        value={note.duration_beats}
                        onChange={(event) =>
                          updateNote(note.id, { duration_beats: Number(event.target.value) })
                        }
                      />
                    </td>
                    <td className="p-1">
                      <input
                        type="number"
                        className="w-20 rounded border border-zinc-700 bg-zinc-800 p-1"
                        value={note.midi}
                        onChange={(event) =>
                          updateNote(note.id, { midi: Number(event.target.value) })
                        }
                      />
                    </td>
                    <td className="p-1">{note.string}</td>
                    <td className="p-1">{note.fret}</td>
                    <td className="p-1">
                      <button
                        type="button"
                        className="text-red-400 hover:text-red-300"
                        onClick={() =>
                          setDraft((current) =>
                            current
                              ? {
                                  ...current,
                                  notes: current.notes.filter((item) => item.id !== note.id),
                                }
                              : current,
                          )
                        }
                      >
                        Удалить
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="flex flex-wrap gap-3">
            <button
              type="button"
              className="rounded border border-zinc-600 px-3 py-2 hover:bg-zinc-800"
              onClick={addNote}
            >
              Добавить ноту
            </button>
            <button
              type="button"
              className="rounded bg-green-700 px-4 py-2 font-medium hover:bg-green-600 disabled:opacity-50"
              disabled={busy}
              onClick={() => void save()}
            >
              Сохранить изменения
            </button>
            <button
              type="button"
              className="rounded bg-zinc-700 px-4 py-2 hover:bg-zinc-600"
              onClick={() => void download("midi")}
            >
              Скачать MIDI
            </button>
            <button
              type="button"
              className="rounded bg-zinc-700 px-4 py-2 hover:bg-zinc-600"
              onClick={() => void download("musicxml")}
            >
              Скачать табы MusicXML
            </button>
          </div>
          <p className="text-xs text-zinc-500">
            Струна и лад пересчитываются при сохранении. Проверьте партию перед игрой.
          </p>
        </section>
      )}
    </main>
  );
};

export const Route = createFileRoute("/")({
  beforeLoad: ({ context }) => {
    const to = context.landingPath();
    if (to !== undefined && to !== "" && to !== "/") {
      throw redirect({ href: to });
    }
  },
  component: Home,
});
