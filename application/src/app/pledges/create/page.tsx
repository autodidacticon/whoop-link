'use client';

import { useState, useEffect, FormEvent } from 'react';
import { useRouter } from 'next/navigation';
import { ArrowLeftIcon, CheckCircleIcon, ExclamationTriangleIcon, InformationCircleIcon } from '@heroicons/react/24/outline';
import Link from 'next/link';
import DatePicker from '@/components/ui/DatePicker';

interface EvaluationPreset {
  id: string;
  label: string;
  description: string | null;
  data_source: string;
  sport_filter: string | null;
  metric: string;
  aggregation: string;
  comparison: string;
  default_unit: string;
  unit_type: string;
  default_target: number | null;
  step: number;
  min_value: number;
  sort_order: number;
  active: boolean;
}

// Derive a short verb from preset metadata for task descriptions
function getTaskVerb(preset: EvaluationPreset): string {
  if (preset.sport_filter === 'running') return 'Run';
  if (preset.sport_filter === 'cycling') return 'Cycle';
  if (preset.sport_filter === 'strength') return 'Lift';
  if (preset.data_source === 'recovery') return 'Recover';
  if (preset.data_source === 'sleep') return 'Sleep';
  if (preset.metric === 'kilojoule') return 'Burn';
  if (preset.metric === 'high_zone_duration_ms') return 'Train';
  return 'Achieve';
}

function Tooltip({ text }: { text: string }) {
  return (
    <div className="group relative inline-flex ml-1.5">
      <InformationCircleIcon className="h-4 w-4 text-gray-500 hover:text-whoop-teal cursor-help transition-colors" />
      <div className="pointer-events-none absolute bottom-full left-1/2 -translate-x-1/2 mb-2 w-64 opacity-0 group-hover:opacity-100 transition-opacity duration-200 z-20">
        <div className="bg-gray-900 border border-gray-700 text-gray-300 text-xs leading-relaxed rounded-lg p-3 shadow-xl">
          {text}
          <div className="absolute top-full left-1/2 -translate-x-1/2 -mt-px">
            <div className="w-2 h-2 bg-gray-900 border-r border-b border-gray-700 transform rotate-45" />
          </div>
        </div>
      </div>
    </div>
  );
}

export default function CreatePledgePage() {
  const router = useRouter();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);

  // Presets from API
  const [presets, setPresets] = useState<EvaluationPreset[]>([]);
  const [presetsLoading, setPresetsLoading] = useState(true);

  // Form state
  const [amount, setAmount] = useState('');
  const [selectedPresetId, setSelectedPresetId] = useState('');
  const [targetValue, setTargetValue] = useState('');
  const [deadlineDate, setDeadlineDate] = useState('');
  const [deadlineTime, setDeadlineTime] = useState('23:59');
  const [isPublic, setIsPublic] = useState(true);

  // Fetch presets on mount
  useEffect(() => {
    async function fetchPresets() {
      try {
        const response = await fetch('/api/pledges/evaluation-presets');
        if (!response.ok) throw new Error('Failed to load evaluation criteria');
        const data = await response.json();
        const fetched: EvaluationPreset[] = data.presets || [];
        setPresets(fetched);
        if (fetched.length > 0) {
          setSelectedPresetId(fetched[0].id);
          setTargetValue((fetched[0].default_target ?? fetched[0].min_value).toString());
        }
      } catch (err) {
        console.error('[CreatePledge] Failed to load presets:', err);
        setError('Failed to load evaluation criteria. Is the backend running?');
      } finally {
        setPresetsLoading(false);
      }
    }
    fetchPresets();
  }, []);

  const selectedPreset = presets.find(p => p.id === selectedPresetId);

  const generateTaskDescription = () => {
    if (!selectedPreset) return '';
    return `${getTaskVerb(selectedPreset)} ${targetValue} ${selectedPreset.default_unit}`;
  };

  // Date constraints: 24 hours to 7 days from now
  const minDeadline = new Date(Date.now() + 24 * 60 * 60 * 1000);
  const maxDeadline = new Date(Date.now() + 7 * 24 * 60 * 60 * 1000);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!selectedPreset) return;

    setError(null);
    setLoading(true);

    try {
      const deadline = new Date(`${deadlineDate}T${deadlineTime}`).toISOString();
      const taskDescription = generateTaskDescription();

      const response = await fetch('/api/pledges', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          task_description: taskDescription,
          amount: parseFloat(amount),
          evaluation_criterion: selectedPresetId,
          target_value: parseFloat(targetValue),
          target_unit: selectedPreset.default_unit,
          deadline,
          is_public: isPublic,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || 'Failed to create pledge');
      }

      setSuccess(true);
      setTimeout(() => { router.push('/pledges'); }, 2000);
    } catch (err: unknown) {
      console.error('[CreatePledge] Error:', err);
      setError(err instanceof Error ? err.message : 'Failed to create pledge');
    } finally {
      setLoading(false);
    }
  };

  const handlePresetChange = (presetId: string) => {
    setSelectedPresetId(presetId);
    const preset = presets.find(p => p.id === presetId);
    if (preset) {
      setTargetValue((preset.default_target ?? preset.min_value).toString());
    }
  };

  const isFormValid =
    selectedPreset &&
    amount.trim().length > 0 &&
    parseFloat(amount) >= 0.01 &&
    parseFloat(amount) <= 10000 &&
    targetValue.trim().length > 0 &&
    parseFloat(targetValue) >= selectedPreset.min_value &&
    deadlineDate.trim().length > 0 &&
    deadlineTime.trim().length > 0;

  // Success state
  if (success) {
    return (
      <div className="min-h-[60vh] flex items-center justify-center">
        <div className="text-center">
          <div className="mx-auto flex items-center justify-center h-16 w-16 rounded-full bg-whoop-teal/20 mb-4">
            <CheckCircleIcon className="h-10 w-10 text-whoop-teal" />
          </div>
          <h2 className="text-2xl font-bold uppercase tracking-wider text-white mb-2">
            Pledge Created!
          </h2>
          <p className="text-gray-400 mb-6">
            Redirecting you to your pledges...
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center gap-4">
        <Link
          href="/pledges"
          className="p-2 rounded-md border border-gray-800 text-gray-400 hover:text-whoop-teal hover:border-whoop-teal transition-colors"
        >
          <ArrowLeftIcon className="h-5 w-5" />
        </Link>
        <div>
          <h1 className="text-2xl font-bold uppercase tracking-wider text-white">Create New Pledge</h1>
          <p className="text-gray-400 mt-1">Commit to your fitness goals</p>
        </div>
      </div>

      {/* Error Alert */}
      {error && (
        <div className="bg-red-500/10 border border-red-500/30 rounded-lg p-4 flex items-start gap-3">
          <ExclamationTriangleIcon className="h-6 w-6 text-red-500 flex-shrink-0 mt-0.5" />
          <div>
            <h3 className="text-red-500 font-semibold">Error Creating Pledge</h3>
            <p className="text-red-400 text-sm mt-1">{error}</p>
          </div>
        </div>
      )}

      {/* Form */}
      <form onSubmit={handleSubmit} className="bg-whoop-black border border-gray-800 rounded-lg shadow-lg p-6">
        <div className="space-y-6">
          {/* Evaluation Criterion */}
          <div>
            <label htmlFor="criterion" className="block text-sm font-semibold text-gray-400 uppercase mb-2">
              Evaluation Criterion *
              <Tooltip text="Choose the metric that WHOOP will use to evaluate your pledge completion. Your device data will be automatically checked against this criterion." />
            </label>
            {presetsLoading ? (
              <div className="w-full h-12 bg-gray-800/50 rounded-md animate-pulse" />
            ) : (
              <select
                id="criterion"
                value={selectedPresetId}
                onChange={(e) => handlePresetChange(e.target.value)}
                required
                className="w-full px-4 py-3 bg-black border border-gray-800 rounded-md text-white focus:outline-none focus:border-whoop-teal"
              >
                {presets.map((preset) => (
                  <option key={preset.id} value={preset.id}>
                    {preset.label}
                  </option>
                ))}
              </select>
            )}
            {selectedPreset?.description && (
              <p className="text-gray-500 text-xs mt-2 flex items-start gap-1.5">
                <InformationCircleIcon className="h-3.5 w-3.5 text-gray-600 mt-0.5 flex-shrink-0" />
                <span>{selectedPreset.description}</span>
              </p>
            )}
          </div>

          {/* Target Value */}
          {selectedPreset && (
            <div>
              <label htmlFor="target" className="block text-sm font-semibold text-gray-400 uppercase mb-2">
                Target Value *
              </label>
              <div className="flex items-center gap-3">
                <input
                  type="number"
                  id="target"
                  value={targetValue}
                  onChange={(e) => setTargetValue(e.target.value)}
                  required
                  min={selectedPreset.min_value}
                  step={selectedPreset.step}
                  className="flex-1 px-4 py-3 bg-black border border-gray-800 rounded-md text-white focus:outline-none focus:border-whoop-teal"
                />
                <div className="px-4 py-3 bg-gray-900 border border-gray-800 rounded-md text-gray-400 font-semibold">
                  {selectedPreset.default_unit}
                </div>
              </div>
              <p className="text-gray-500 text-xs mt-1">
                Minimum: {selectedPreset.min_value} {selectedPreset.default_unit}
              </p>
            </div>
          )}

          {/* Amount */}
          <div>
            <label htmlFor="amount" className="block text-sm font-semibold text-gray-400 uppercase mb-2">
              Pledge Amount (USD) *
            </label>
            <div className="relative">
              <div className="absolute inset-y-0 left-0 pl-4 flex items-center pointer-events-none">
                <span className="text-gray-400 font-bold">$</span>
              </div>
              <input
                type="number"
                id="amount"
                value={amount}
                onChange={(e) => setAmount(e.target.value)}
                required
                min={0.01}
                max={10000}
                step={0.01}
                placeholder="0.00"
                className="w-full pl-8 pr-4 py-3 bg-black border border-gray-800 rounded-md text-white placeholder-gray-500 focus:outline-none focus:border-whoop-teal"
              />
            </div>
            <p className="text-gray-500 text-xs mt-1">
              Range: $0.01 - $10,000.00
            </p>
          </div>

          {/* Deadline */}
          <div>
            <label className="block text-sm font-semibold text-gray-400 uppercase mb-2">
              Deadline *
            </label>
            <div className="grid grid-cols-2 gap-3">
              <DatePicker
                value={deadlineDate}
                onChange={setDeadlineDate}
                minDate={minDeadline}
                maxDate={maxDeadline}
                placeholder="Select date"
              />
              <input
                type="time"
                id="deadline-time"
                value={deadlineTime}
                onChange={(e) => setDeadlineTime(e.target.value)}
                required
                className="px-4 py-3 bg-black border border-gray-800 rounded-md text-white focus:outline-none focus:border-whoop-teal"
              />
            </div>
            <p className="text-gray-500 text-xs mt-1">
              Deadline must be between 24 hours and 7 days from now
            </p>
          </div>

          {/* Summary */}
          {selectedPreset && (
            <div className="bg-black/50 border border-gray-800 rounded-lg p-4">
              <h3 className="text-sm font-semibold text-gray-400 uppercase mb-3">Pledge Summary</h3>
              <div className="space-y-2 text-sm">
                {deadlineDate && targetValue && (
                  <div className="mb-3 pb-3 border-b border-gray-700">
                    <span className="text-white font-semibold text-base">
                      {generateTaskDescription()}
                    </span>
                  </div>
                )}
                <div className="flex justify-between">
                  <span className="text-gray-400">Target:</span>
                  <span className="text-white font-semibold">
                    {targetValue || '0'} {selectedPreset.default_unit} {selectedPreset.label}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-400">Amount at Risk:</span>
                  <span className="text-whoop-teal font-bold text-lg">
                    ${amount || '0.00'}
                  </span>
                </div>
                {deadlineDate && (
                  <div className="flex justify-between">
                    <span className="text-gray-400">Deadline:</span>
                    <span className="text-white font-semibold">
                      {new Date(`${deadlineDate}T${deadlineTime}`).toLocaleString('en-US', {
                        month: 'short',
                        day: 'numeric',
                        year: 'numeric',
                        hour: 'numeric',
                        minute: '2-digit',
                      })}
                    </span>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Actions */}
          <div className="flex gap-4 pt-4">
            <button
              type="button"
              onClick={() => router.push('/pledges')}
              disabled={loading}
              className="flex-1 px-6 py-3 bg-black border border-gray-800 text-white font-semibold rounded-md hover:border-gray-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={loading || !isFormValid}
              className={`flex-1 px-6 py-3 font-bold uppercase tracking-wider rounded-md border-2 ${
                isFormValid && !loading
                  ? 'bg-black border-whoop-teal text-whoop-teal cursor-pointer'
                  : 'bg-black border-gray-700 text-gray-500 cursor-not-allowed opacity-50'
              }`}
            >
              {loading ? (
                <span className="flex items-center justify-center gap-2">
                  <svg className="animate-spin h-5 w-5" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                  </svg>
                  Creating Pledge...
                </span>
              ) : (
                'Create Pledge'
              )}
            </button>
          </div>

          {/* Public visibility toggle */}
          <div className="flex items-center justify-between p-4 bg-gray-900/50 border border-gray-800 rounded-lg">
            <div className="flex items-start gap-2">
              <InformationCircleIcon className="h-5 w-5 text-gray-500 flex-shrink-0 mt-0.5" />
              <div>
                <p className="text-sm font-semibold text-white">Public Pledge</p>
                <p className="text-xs text-gray-400 mt-0.5">
                  {isPublic
                    ? 'Your pledge will be visible to everyone for accountability.'
                    : 'Only you can see this pledge.'}
                </p>
              </div>
            </div>
            <button
              type="button"
              role="switch"
              aria-checked={isPublic}
              onClick={() => setIsPublic(!isPublic)}
              className={`relative inline-flex h-6 w-11 flex-shrink-0 cursor-pointer rounded-full border-2 border-transparent transition-colors duration-200 ${
                isPublic ? 'bg-whoop-teal' : 'bg-gray-700'
              }`}
            >
              <span
                className={`pointer-events-none inline-block h-5 w-5 transform rounded-full bg-white shadow transition duration-200 ${
                  isPublic ? 'translate-x-5' : 'translate-x-0'
                }`}
              />
            </button>
          </div>

          {/* Form validation hint */}
          {!isFormValid && !loading && !presetsLoading && (
            <div className="text-center text-gray-500 text-sm mt-2">
              Please fill in all required fields to create your pledge
            </div>
          )}
        </div>
      </form>

      {/* Info Box */}
      <div className="bg-whoop-teal/10 border border-whoop-teal/30 rounded-lg p-4">
        <h3 className="text-whoop-teal font-semibold mb-2">How Pledges Work</h3>
        <ul className="text-gray-300 text-sm space-y-1">
          <li>* Set a fitness goal and put money on the line</li>
          <li>* Your WHOOP data will be automatically evaluated</li>
          <li>* You choose whether your pledge is public or private</li>
          <li>* If you meet your goal, you keep your money</li>
          <li>* If you don&apos;t meet your goal, the amount goes to charity</li>
        </ul>
      </div>
    </div>
  );
}
