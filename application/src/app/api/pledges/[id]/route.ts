import { NextResponse } from 'next/server';
import { getPledge } from '@/lib/backend-api';

export async function GET(
  request: Request,
  { params }: { params: Promise<{ id: string }> }
) {
  try {
    const { id } = await params;
    const pledge = await getPledge(parseInt(id));
    return NextResponse.json(pledge);
  } catch (error) {
    return NextResponse.json(
      { error: error instanceof Error ? error.message : 'Failed to fetch pledge' },
      { status: 500 }
    );
  }
}
