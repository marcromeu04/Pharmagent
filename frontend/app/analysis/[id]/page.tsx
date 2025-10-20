'use client';

import { useEffect, useState } from 'react';
import { ChevronRight, ChevronDown } from 'lucide-react';

interface AnalysisPageProps {
  params: { id: string };
}

export default function AnalysisPage({ params }: AnalysisPageProps) {
  const [analysis, setAnalysis] = useState<any>(null);
  const [chain, setChain] = useState<any[]>([]);
  const [expandedSteps, setExpandedSteps] = useState<Set<number>>(new Set());

  useEffect(() => {
    const interval = setInterval(fetchData, 2000);
    fetchData();
    return () => clearInterval(interval);
  }, [params.id]);

  const fetchData = async () => {
    const analysisRes = await fetch(`http://localhost:8000/api/analysis/${params.id}`);
    const analysisData = await analysisRes.json();
    setAnalysis(analysisData);

    const chainRes = await fetch(`http://localhost:8000/api/analysis/${params.id}/chain`);
    const chainData = await chainRes.json();
    setChain(chainData.steps || []);
  };

  const toggleStep = (stepNum: number) => {
    const newExpanded = new Set(expandedSteps);
    if (newExpanded.has(stepNum)) {
      newExpanded.delete(stepNum);
    } else {
      newExpanded.add(stepNum);
    }
    setExpandedSteps(newExpanded);
  };

  if (!analysis) return <div>Loading...</div>;

  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <div className="max-w-6xl mx-auto">
        <div className="bg-white rounded-lg shadow p-6 mb-6">
          <h1 className="text-3xl font-bold mb-2">Analysis {params.id}</h1>
          <div className="flex gap-4">
            <span className="text-sm">Type: {analysis.type}</span>
            <span className={`text-sm font-semibold ${
              analysis.status === 'completed' ? 'text-green-600' :
              analysis.status === 'processing' ? 'text-blue-600' :
              analysis.status === 'failed' ? 'text-red-600' :
              'text-gray-600'
            }`}>
              Status: {analysis.status}
            </span>
          </div>
        </div>

        {analysis.status === 'completed' && analysis.results && (
          <div className="bg-white rounded-lg shadow p-6 mb-6">
            <h2 className="text-2xl font-bold mb-4">Results</h2>
            <div className="prose">
              {analysis.type === 'protocol_review' && (
                <div>
                  <h3>Compliance Status</h3>
                  <p className={analysis.results.compliant ? 'text-green-600' : 'text-red-600'}>
                    {analysis.results.compliant ? '✓ Compliant' : '✗ Non-Compliant'}
                  </p>

                  <h3>Findings</h3>
                  <ul>
                    {analysis.results.violations?.map((v: any, i: number) => (
                      <li key={i} className={v.status === 'pass' ? 'text-green-600' : 'text-red-600'}>
                        {v.rule}: {v.status === 'pass' ? 'PASS' : 'FAIL'}
                        <br />
                        <small>{v.description}</small>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          </div>
        )}

        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-2xl font-bold mb-4">Chain of Work</h2>
          <p className="text-sm text-gray-600 mb-4">
            Auditable trail of every decision and action
          </p>

          <div className="space-y-2">
            {chain.map((step) => {
              const isExpanded = expandedSteps.has(step.step);

              return (
                <div key={step.step} className="border rounded-lg hover:shadow-sm transition">
                  <button
                    onClick={() => toggleStep(step.step)}
                    className="w-full px-4 py-3 flex items-center gap-3 text-left"
                  >
                    {isExpanded ? (
                      <ChevronDown className="w-4 h-4 text-gray-500" />
                    ) : (
                      <ChevronRight className="w-4 h-4 text-gray-500" />
                    )}

                    <span className="text-sm text-gray-500 font-mono">
                      Step {step.step}
                    </span>

                    <span className="flex-1 font-medium">
                      {step.action}
                    </span>

                    <span className={`px-2 py-1 text-xs rounded-full ${
                      step.confidence >= 0.9 ? 'bg-green-100 text-green-800' :
                      step.confidence >= 0.7 ? 'bg-yellow-100 text-yellow-800' :
                      'bg-red-100 text-red-800'
                    }`}>
                      {Math.round((step.confidence || 0) * 100)}% confident
                    </span>

                    {step.execution_time_ms && (
                      <span className="text-xs text-gray-500">
                        {step.execution_time_ms}ms
                      </span>
                    )}
                  </button>

                  {isExpanded && (
                    <div className="px-4 pb-4 space-y-3 border-t">
                      <div>
                        <h4 className="text-sm font-semibold text-gray-700 mb-1">
                          Reasoning:
                        </h4>
                        <p className="text-sm text-gray-600">
                          {step.reasoning}
                        </p>
                      </div>

                      <div className="text-xs text-gray-400">
                        {step.timestamp ? new Date(step.timestamp).toLocaleString() : 'N/A'}
                      </div>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
}
