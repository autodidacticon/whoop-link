import { NextResponse } from 'next/server';
import { getCurrentUser } from '@/lib/backend-api';

export async function GET() {
  try {
    const user = await getCurrentUser();
    return NextResponse.json(user);
  } catch (error) {
    return NextResponse.json(
      { error: error instanceof Error ? error.message : 'Failed to fetch current user' },
      { status: 500 }
    );
  }
}
