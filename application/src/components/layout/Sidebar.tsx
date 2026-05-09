'use client';

import { useState } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import Image from 'next/image';
import {
  HomeIcon,
  PlusIcon,
  ListBulletIcon,
  UserGroupIcon,
  ChartBarIcon,
  XMarkIcon
} from '@heroicons/react/24/outline';
import { useAuth } from '@/contexts/AuthContext';

const allNavigationItems = [
  { name: 'Dashboard', href: '/', icon: HomeIcon, requiresAuth: true },
  { name: 'Create Pledge', href: '/pledges/create', icon: PlusIcon, requiresAuth: true },
  { name: 'Public Pledges', href: '/pledges', icon: ListBulletIcon, requiresAuth: false },
  { name: 'Users', href: '/users', icon: UserGroupIcon, requiresAuth: false },
  { name: 'Analytics', href: '/analytics', icon: ChartBarIcon, requiresAuth: false },
];

interface SidebarProps {
  isOpen: boolean;
  onToggle: () => void;
}

export default function Sidebar({ isOpen, onToggle }: SidebarProps) {
  const pathname = usePathname();
  const { isAuthenticated } = useAuth();

  // Filter navigation items based on authentication status
  const navigation = allNavigationItems.filter(item => 
    !item.requiresAuth || isAuthenticated
  );

  return (
    <>
      {/* Mobile backdrop */}
      {isOpen && (
        <div
          className="fixed inset-0 bg-black bg-opacity-50 z-40 lg:hidden"
          onClick={onToggle}
        />
      )}

      {/* Sidebar */}
      <div className={`
        fixed inset-y-0 left-0 z-50 w-64 bg-whoop-black shadow-lg transform transition-transform duration-300 ease-in-out
        ${isOpen ? 'translate-x-0' : '-translate-x-full'}
        lg:translate-x-0 lg:static lg:inset-0 lg:flex lg:flex-col
      `}>
        <div className="flex items-center justify-between h-16 px-4 border-b border-gray-800">
          <div className="flex items-center gap-3">
            <Image
              src="/whoop/Wordmark/WHOOP Logo White.svg"
              alt="WHOOP"
              width={100}
              height={24}
              priority
            />
            <span className="text-whoop-white text-lg">Pledge</span>
          </div>
          <button
            onClick={onToggle}
            aria-label="Close sidebar"
            className="lg:hidden p-2 rounded-md text-gray-400 hover:text-whoop-white hover:bg-gray-800"
          >
            <XMarkIcon className="h-6 w-6" />
          </button>
        </div>

        <nav className="flex-1 mt-8 px-4">
          <ul className="space-y-2">
            {navigation.map((item) => {
              const isActive = pathname === item.href;
              return (
                <li key={item.name}>
                  <Link
                    href={item.href}
                    className={`
                      flex items-center px-4 py-3 text-sm font-semibold rounded-lg transition-colors border-2
                      ${isActive
                        ? 'bg-black border-whoop-white text-whoop-white'
                        : 'bg-black border-transparent text-whoop-white hover:bg-gray-800 hover:border-transparent'
                      }
                    `}
                  >
                    <item.icon className="mr-3 h-5 w-5" />
                    {item.name}
                  </Link>
                </li>
              );
            })}
          </ul>
        </nav>
      </div>
    </>
  );
}
