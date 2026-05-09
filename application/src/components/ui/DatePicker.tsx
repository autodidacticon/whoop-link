'use client';

import { useState, useRef, useEffect } from 'react';
import { ChevronLeftIcon, ChevronRightIcon, CalendarDaysIcon } from '@heroicons/react/24/outline';

interface DatePickerProps {
  value: string; // YYYY-MM-DD
  onChange: (date: string) => void;
  minDate?: Date;
  maxDate?: Date;
  placeholder?: string;
}

const DAYS = ['Su', 'Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa'];
const MONTHS = [
  'January', 'February', 'March', 'April', 'May', 'June',
  'July', 'August', 'September', 'October', 'November', 'December',
];

function toDateString(d: Date): string {
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, '0');
  const day = String(d.getDate()).padStart(2, '0');
  return `${y}-${m}-${day}`;
}

function stripTime(d: Date): Date {
  return new Date(d.getFullYear(), d.getMonth(), d.getDate());
}

export default function DatePicker({ value, onChange, minDate, maxDate, placeholder = 'Select date' }: DatePickerProps) {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);

  // Determine which month to show
  const selected = value ? new Date(value + 'T00:00:00') : null;
  const [viewYear, setViewYear] = useState(() => (selected ?? new Date()).getFullYear());
  const [viewMonth, setViewMonth] = useState(() => (selected ?? new Date()).getMonth());

  // Close on outside click
  useEffect(() => {
    function handleClick(e: MouseEvent) {
      if (ref.current && !ref.current.contains(e.target as Node)) {
        setOpen(false);
      }
    }
    if (open) {
      document.addEventListener('mousedown', handleClick);
      return () => document.removeEventListener('mousedown', handleClick);
    }
  }, [open]);

  // Close on Escape
  useEffect(() => {
    function handleKey(e: KeyboardEvent) {
      if (e.key === 'Escape') setOpen(false);
    }
    if (open) {
      document.addEventListener('keydown', handleKey);
      return () => document.removeEventListener('keydown', handleKey);
    }
  }, [open]);

  // Build calendar grid
  const firstDay = new Date(viewYear, viewMonth, 1).getDay();
  const daysInMonth = new Date(viewYear, viewMonth + 1, 0).getDate();
  const prevMonthDays = new Date(viewYear, viewMonth, 0).getDate();

  const cells: { day: number; current: boolean; date: Date }[] = [];

  // Previous month padding
  for (let i = firstDay - 1; i >= 0; i--) {
    const d = prevMonthDays - i;
    cells.push({ day: d, current: false, date: new Date(viewYear, viewMonth - 1, d) });
  }

  // Current month
  for (let d = 1; d <= daysInMonth; d++) {
    cells.push({ day: d, current: true, date: new Date(viewYear, viewMonth, d) });
  }

  // Next month padding to fill 6 rows
  const remaining = 42 - cells.length;
  for (let d = 1; d <= remaining; d++) {
    cells.push({ day: d, current: false, date: new Date(viewYear, viewMonth + 1, d) });
  }

  const minStripped = minDate ? stripTime(minDate) : null;
  const maxStripped = maxDate ? stripTime(maxDate) : null;

  function isDisabled(date: Date): boolean {
    const d = stripTime(date);
    if (minStripped && d < minStripped) return true;
    if (maxStripped && d > maxStripped) return true;
    return false;
  }

  function isSelected(date: Date): boolean {
    if (!selected) return false;
    return toDateString(date) === toDateString(selected);
  }

  function isToday(date: Date): boolean {
    return toDateString(date) === toDateString(new Date());
  }

  function prevMonth() {
    if (viewMonth === 0) {
      setViewMonth(11);
      setViewYear(viewYear - 1);
    } else {
      setViewMonth(viewMonth - 1);
    }
  }

  function nextMonth() {
    if (viewMonth === 11) {
      setViewMonth(0);
      setViewYear(viewYear + 1);
    } else {
      setViewMonth(viewMonth + 1);
    }
  }

  function selectDate(date: Date) {
    onChange(toDateString(date));
    setOpen(false);
  }

  // Format display value
  const displayValue = selected
    ? selected.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
    : '';

  return (
    <div ref={ref} className="relative">
      {/* Trigger button */}
      <button
        type="button"
        onClick={() => setOpen(!open)}
        className={`w-full flex items-center gap-3 px-4 py-3 bg-black border rounded-md text-left transition-colors focus:outline-none ${
          open ? 'border-whoop-teal' : 'border-gray-800 hover:border-gray-700'
        }`}
      >
        <CalendarDaysIcon className="h-5 w-5 text-gray-500 flex-shrink-0" />
        <span className={displayValue ? 'text-white' : 'text-gray-500'}>
          {displayValue || placeholder}
        </span>
      </button>

      {/* Dropdown calendar */}
      {open && (
        <div className="absolute z-30 mt-2 left-0 w-[308px] bg-gray-950 border border-gray-800 rounded-lg shadow-2xl p-4 animate-in fade-in duration-150">
          {/* Month/Year header */}
          <div className="flex items-center justify-between mb-3">
            <button
              type="button"
              onClick={prevMonth}
              className="p-1.5 rounded-md text-gray-400 hover:text-whoop-teal hover:bg-gray-800 transition-colors"
            >
              <ChevronLeftIcon className="h-4 w-4" />
            </button>
            <span className="text-white font-semibold text-sm tracking-wide">
              {MONTHS[viewMonth]} {viewYear}
            </span>
            <button
              type="button"
              onClick={nextMonth}
              className="p-1.5 rounded-md text-gray-400 hover:text-whoop-teal hover:bg-gray-800 transition-colors"
            >
              <ChevronRightIcon className="h-4 w-4" />
            </button>
          </div>

          {/* Day-of-week headers */}
          <div className="grid grid-cols-7 mb-1">
            {DAYS.map((d) => (
              <div key={d} className="text-center text-[11px] font-semibold text-gray-500 uppercase py-1">
                {d}
              </div>
            ))}
          </div>

          {/* Calendar grid */}
          <div className="grid grid-cols-7">
            {cells.map((cell, i) => {
              const disabled = isDisabled(cell.date);
              const sel = isSelected(cell.date);
              const today = isToday(cell.date);

              return (
                <button
                  key={i}
                  type="button"
                  disabled={disabled}
                  onClick={() => selectDate(cell.date)}
                  className={`
                    h-9 w-9 mx-auto rounded-full text-sm font-medium flex items-center justify-center transition-colors
                    ${!cell.current ? 'text-gray-700' : ''}
                    ${cell.current && !disabled && !sel ? 'text-gray-300 hover:bg-whoop-teal/20 hover:text-whoop-teal' : ''}
                    ${disabled ? 'text-gray-800 cursor-not-allowed' : 'cursor-pointer'}
                    ${sel ? 'bg-whoop-teal text-black font-bold' : ''}
                    ${today && !sel ? 'ring-1 ring-gray-600' : ''}
                  `}
                >
                  {cell.day}
                </button>
              );
            })}
          </div>

          {/* Quick actions */}
          {minDate && maxDate && (
            <div className="mt-3 pt-3 border-t border-gray-800 flex gap-2">
              <button
                type="button"
                onClick={() => selectDate(minDate)}
                className="flex-1 text-xs py-1.5 rounded-md bg-gray-900 border border-gray-800 text-gray-400 hover:text-whoop-teal hover:border-whoop-teal/50 transition-colors"
              >
                Tomorrow
              </button>
              <button
                type="button"
                onClick={() => {
                  const d = new Date();
                  d.setDate(d.getDate() + 3);
                  if (!isDisabled(d)) selectDate(d);
                }}
                className="flex-1 text-xs py-1.5 rounded-md bg-gray-900 border border-gray-800 text-gray-400 hover:text-whoop-teal hover:border-whoop-teal/50 transition-colors"
              >
                3 Days
              </button>
              <button
                type="button"
                onClick={() => selectDate(maxDate)}
                className="flex-1 text-xs py-1.5 rounded-md bg-gray-900 border border-gray-800 text-gray-400 hover:text-whoop-teal hover:border-whoop-teal/50 transition-colors"
              >
                1 Week
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
