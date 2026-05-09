# Wellness Pledge Frontend

A Next.js 14 TypeScript application for the fitness pledge platform with Whoop device integration.

## Features

- **Next.js 14** with App Router for modern React development
- **TypeScript** for type safety and better developer experience
- **Tailwind CSS** for responsive styling and dark mode support
- **Server-Side Rendering (SSR)** and Static Site Generation (SSG)
- **Responsive Design** with collapsible sidebar navigation
- **Component Library** with reusable UI components

## Project Structure

```
src/
├── app/                    # Next.js App Router pages
│   ├── layout.tsx         # Root layout with navigation
│   ├── page.tsx           # Dashboard page
│   ├── pledges/           # Pledge management pages
│   ├── users/             # User management pages
│   ├── analytics/         # Analytics dashboard
│   └── settings/          # Settings page
├── components/            # Reusable components
│   ├── layout/            # Layout components (Sidebar, Header, Layout)
│   └── ui/                # UI components (Button, Card, etc.)
├── lib/                   # Utility functions and configurations
└── types/                 # TypeScript type definitions
```

## Getting Started

### Prerequisites

- Node.js 18+ 
- npm or yarn

### Installation

```bash
# Install dependencies
npm install

# Start development server
npm run dev

# Build for production
npm run build

# Start production server
npm start
```

### Development

The application runs on `http://localhost:3000` by default.

## Key Components

### Layout System
- **Layout**: Main application wrapper with sidebar and header
- **Sidebar**: Collapsible navigation with responsive design
- **Header**: Top navigation bar with user profile

### UI Components
- **Button**: Configurable button component with variants
- **Card**: Reusable card component with header and content sections

### Pages
- **Dashboard**: Main dashboard with statistics and recent pledges
- **Pledges**: Pledge management interface
- **Users**: User browser and statistics
- **Analytics**: System-wide analytics and insights
- **Settings**: User preferences and account management

## Technologies

- **Next.js 14**: React framework with App Router
- **TypeScript**: Type-safe JavaScript
- **Tailwind CSS**: Utility-first CSS framework
- **Heroicons**: Beautiful SVG icons
- **React 19**: Latest React features

## Responsive Design

The application is fully responsive with:
- Mobile-first design approach
- Collapsible sidebar for mobile devices
- Responsive grid layouts
- Dark mode support
- Touch-friendly interface

## Development Scripts

```bash
npm run dev      # Start development server with Turbopack
npm run build    # Build for production with Turbopack
npm run start    # Start production server
npm run lint     # Run ESLint
```

## Next Steps

This foundation provides the structure for implementing:
- Authentication system with NextAuth.js
- State management with Zustand
- API client for backend communication
- Pledge creation and management forms
- User profile and settings
- Analytics and reporting features