'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { Upload } from 'lucide-react';

export default function HomePage() {
  const [files, setFiles] = useState<File[]>([]);
  const [analysisType, setAnalysisType] = useState('protocol_review');
  const [uploading, setUploading] = useState(false);
  const router = useRouter();

  const handleUpload = async () => {
    if (files.length === 0) return;

    setUploading(true);

    const formData = new FormData();
    files.forEach(file => formData.append('files', file));
    formData.append('analysis_type', analysisType);

    try {
      const response = await fetch('http://localhost:8000/api/analysis', {
        method: 'POST',
        body: formData
      });

      const data = await response.json();
      router.push(`/analysis/${data.id}`);
    } catch (error) {
      console.error('Upload failed:', error);
      alert('Upload failed');
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <div className="max-w-4xl mx-auto">
        <h1 className="text-4xl font-bold mb-8">Buildr Pharma</h1>

        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-2xl font-semibold mb-4">New Analysis</h2>

          <div className="mb-6">
            <label className="block text-sm font-medium mb-2">
              Analysis Type
            </label>
            <select
              value={analysisType}
              onChange={(e) => setAnalysisType(e.target.value)}
              className="w-full border rounded p-2"
            >
              <option value="protocol_review">Protocol Review (FDA Compliance)</option>
              <option value="ae_processing">Adverse Event Processing</option>
              <option value="bid_analysis">Bid Analysis (Construction)</option>
            </select>
          </div>

          <div className="mb-6">
            <label className="block text-sm font-medium mb-2">
              Upload Documents
            </label>
            <div className="border-2 border-dashed rounded-lg p-8 text-center">
              <Upload className="mx-auto mb-4 text-gray-400" size={48} />
              <input
                type="file"
                multiple
                onChange={(e) => setFiles(Array.from(e.target.files || []))}
                className="hidden"
                id="file-upload"
              />
              <label
                htmlFor="file-upload"
                className="cursor-pointer text-blue-600 hover:underline"
              >
                Choose files or drag here
              </label>

              {files.length > 0 && (
                <div className="mt-4">
                  <p className="font-medium">{files.length} files selected:</p>
                  <ul className="text-sm text-gray-600">
                    {files.map((f, i) => <li key={i}>{f.name}</li>)}
                  </ul>
                </div>
              )}
            </div>
          </div>

          <button
            onClick={handleUpload}
            disabled={files.length === 0 || uploading}
            className="w-full bg-blue-600 text-white py-3 rounded-lg font-semibold hover:bg-blue-700 disabled:bg-gray-300"
          >
            {uploading ? 'Uploading...' : 'Start Analysis'}
          </button>
        </div>
      </div>
    </div>
  );
}
