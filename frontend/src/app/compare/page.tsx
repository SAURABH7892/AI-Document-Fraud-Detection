'use client';

import React, { useEffect, useMemo, useState } from 'react';
import Link from 'next/link';
import { AlertCircle, CheckCircle2, GitCompareArrows, Loader2, ShieldAlert, UploadCloud } from 'lucide-react';
import { api } from '@/lib/api';
import { DocumentItem } from '@/types';
import { AuthGuard } from '@/components/AuthGuard';

type ComparisonResult = {
  comparison_status: 'CONSISTENT' | 'INCONSISTENT' | 'REVIEW_REQUIRED';
  document_count: number;
  documents: Array<{ id: string; filename: string; document_type: string; status: string }>;
  field_comparisons: Array<{
    field_name: string;
    status: 'MATCH' | 'MISMATCH' | 'UNAVAILABLE';
    values: Array<{ document_id: string; filename: string; value: string | null; confidence: number | null; available: boolean; reason: string | null }>;
  }>;
  mismatches: Array<{ field_name: string; severity: string; message: string; values: Array<{ document_id: string; filename: string; value: string | null; confidence: number | null }> }>;
  unavailable_fields: Array<{ field_name: string; documents_missing: string[] }>;
  academic_timeline: Array<{ document_id: string; filename: string; date: string; document_type: string }>;
  limitations: string[];
  review_recommended: boolean;
};

const labelFor = (value: string) => value.replaceAll('_', ' ').replace(/\b\w/g, (c) => c.toUpperCase());

export default function CompareDocumentsPage() {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [selected, setSelected] = useState<string[]>([]);
  const [result, setResult] = useState<ComparisonResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [comparing, setComparing] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    api.listDocuments()
      .then(setDocuments)
      .catch((err: Error) => setError(err.message || 'Unable to load documents'))
      .finally(() => setLoading(false));
  }, []);

  const readyDocuments = useMemo(
    () => documents.filter((doc) => doc.status === 'COMPLETED'),
    [documents]
  );

  const toggleDocument = (id: string) => {
    setSelected((current) => current.includes(id)
      ? current.filter((item) => item !== id)
      : current.length < 5 ? [...current, id] : current
    );
    setResult(null);
    setError('');
  };

  const runComparison = async () => {
    if (selected.length < 2 || selected.length > 5) return;
    setComparing(true);
    setError('');
    setResult(null);
    try {
      const data = await api.compareDocuments(selected);
      setResult(data);
    } catch (err: any) {
      setError(err.message || 'Comparison could not be completed');
    } finally {
      setComparing(false);
    }
  };

  const statusStyle = (status: string) => {
    if (status === 'MATCH' || status === 'CONSISTENT') return 'bg-emerald-50 text-emerald-700 border-emerald-200';
    if (status === 'MISMATCH' || status === 'INCONSISTENT') return 'bg-rose-50 text-rose-700 border-rose-200';
    return 'bg-amber-50 text-amber-800 border-amber-200';
  };

  return (
    <AuthGuard>
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-7">
        <header className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 text-sky-700 mb-2">
              <GitCompareArrows className="w-5 h-5" />
              <span className="text-xs font-bold uppercase tracking-wider">Cross-Document Intelligence</span>
            </div>
            <h1 className="text-2xl font-extrabold tracking-tight text-slate-900">Compare Academic Documents</h1>
            <p className="text-sm text-slate-500 mt-1">Compare extracted identity, institution, course, and academic details across 2–5 documents.</p>
          </div>
          <Link href="/upload" className="inline-flex items-center gap-2 rounded-lg bg-sky-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-sky-700">
            <UploadCloud className="w-4 h-4" /> Upload document
          </Link>
        </header>

        <section className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <div>
              <h2 className="font-bold text-slate-900">Select documents</h2>
              <p className="text-xs text-slate-500 mt-1">Only documents with completed analysis can be compared. Select at least 2 and up to 5.</p>
            </div>
            <span className="text-xs font-semibold text-slate-600">{selected.length}/5 selected</span>
          </div>

          {loading ? (
            <div className="py-10 text-center text-sm text-slate-500"><Loader2 className="w-4 h-4 animate-spin inline mr-2" />Loading your documents…</div>
          ) : readyDocuments.length === 0 ? (
            <div className="rounded-xl bg-slate-50 p-8 text-center text-sm text-slate-600">
              No completed documents available yet. <Link href="/upload" className="text-sky-700 font-semibold">Upload and analyze documents</Link> first.
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {readyDocuments.map((doc) => (
                <label key={doc.id} className={`flex items-start gap-3 rounded-xl border p-4 cursor-pointer transition-colors ${selected.includes(doc.id) ? 'border-sky-400 bg-sky-50/70' : 'border-slate-200 hover:border-slate-300'}`}>
                  <input
                    type="checkbox"
                    checked={selected.includes(doc.id)}
                    onChange={() => toggleDocument(doc.id)}
                    disabled={!selected.includes(doc.id) && selected.length >= 5}
                    className="mt-1 h-4 w-4 accent-sky-600"
                  />
                  <span className="min-w-0">
                    <span className="block text-sm font-semibold text-slate-800 break-words">{doc.original_filename}</span>
                    <span className="block text-xs text-slate-500 mt-1">{doc.document_type} · {new Date(doc.created_at).toLocaleDateString()}</span>
                  </span>
                </label>
              ))}
            </div>
          )}

          {documents.some((doc) => doc.status !== 'COMPLETED') && (
            <p className="text-xs text-slate-500">Documents still processing or failed are excluded from this comparison.</p>
          )}
          <div className="flex flex-col sm:flex-row sm:items-center gap-3">
            <button
              onClick={runComparison}
              disabled={selected.length < 2 || comparing}
              className="inline-flex items-center justify-center gap-2 rounded-lg bg-slate-900 px-5 py-2.5 text-sm font-semibold text-white hover:bg-slate-700 disabled:opacity-40 disabled:cursor-not-allowed"
            >
              {comparing ? <Loader2 className="w-4 h-4 animate-spin" /> : <GitCompareArrows className="w-4 h-4" />}
              {comparing ? 'Comparing…' : 'Compare selected documents'}
            </button>
            <span className="text-xs text-slate-500">Your documents remain private to your account.</span>
          </div>
        </section>

        {error && <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700"><AlertCircle className="w-4 h-4 inline mr-2" />{typeof error === 'string' ? error : 'Comparison failed. Please try again.'}</div>}

        {result && (
          <div className="space-y-5">
            <section className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div>
                  <p className="text-xs text-slate-500 font-semibold uppercase tracking-wide">Overall comparison result</p>
                  <h2 className="text-xl font-extrabold text-slate-900 mt-1">{labelFor(result.comparison_status)}</h2>
                  <p className="text-xs text-slate-500 mt-1">{result.document_count} documents compared · {result.mismatches.length} mismatches · {result.unavailable_fields.length} unavailable fields</p>
                </div>
                <span className={`inline-flex items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-bold ${statusStyle(result.comparison_status)}`}>
                  {result.comparison_status === 'CONSISTENT' ? <CheckCircle2 className="w-4 h-4" /> : <ShieldAlert className="w-4 h-4" />}
                  {result.comparison_status === 'CONSISTENT' ? 'No conflicts found in available fields' : 'Review recommended'}
                </span>
              </div>
              <div className="mt-4 flex flex-wrap gap-2">
                {result.documents.map((doc) => <span key={doc.id} className="rounded-lg bg-slate-100 px-3 py-1.5 text-xs text-slate-700">{doc.filename}</span>)}
              </div>
            </section>

            <section className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm">
              <h3 className="font-bold text-slate-900 mb-4">Field-by-field comparison</h3>
              <div className="space-y-3">
                {result.field_comparisons.map((field) => (
                  <div key={field.field_name} className="rounded-xl border border-slate-200 p-4">
                    <div className="flex items-center justify-between gap-3 mb-3">
                      <h4 className="text-sm font-semibold text-slate-800">{labelFor(field.field_name)}</h4>
                      <span className={`rounded-full border px-2.5 py-1 text-[10px] font-bold ${statusStyle(field.status)}`}>{field.status}</span>
                    </div>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                      {field.values.map((value) => (
                        <div key={value.document_id} className="bg-slate-50 rounded-lg p-3">
                          <p className="text-[11px] text-slate-500 truncate">{value.filename}</p>
                          <p className="text-sm font-medium text-slate-800 mt-1 break-words">{value.value || 'Unavailable'}</p>
                          {value.confidence !== null && <p className="text-[10px] text-slate-400 mt-1">Extraction signal: {(value.confidence * 100).toFixed(0)}%</p>}
                          {value.reason && <p className="text-[10px] text-amber-700 mt-1">{value.reason}</p>}
                        </div>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </section>

            {result.academic_timeline.length > 0 && (
              <section className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm">
                <h3 className="font-bold text-slate-900 mb-4">Academic timeline (extracted issue dates)</h3>
                <ol className="space-y-3">
                  {result.academic_timeline.map((item) => (
                    <li key={item.document_id} className="flex items-center gap-3">
                      <span className="w-2.5 h-2.5 rounded-full bg-sky-600 shrink-0" />
                      <span className="text-sm font-semibold text-slate-800">{item.date}</span>
                      <span className="text-xs text-slate-500">{item.filename}</span>
                    </li>
                  ))}
                </ol>
              </section>
            )}

            <section className="rounded-xl border border-amber-200 bg-amber-50/70 p-5">
              <h3 className="font-bold text-amber-900 text-sm">Important limitations</h3>
              <ul className="list-disc pl-5 mt-2 space-y-1 text-xs text-amber-900/80">
                {result.limitations.map((item, index) => <li key={index}>{item}</li>)}
              </ul>
            </section>
          </div>
        )}
      </main>
    </AuthGuard>
  );
}
