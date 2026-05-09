'use server';

/**
 * Server Actions for pledge mutations.
 * These functions run on the server and can be called from Client Components.
 */

import { revalidatePath } from 'next/cache';
import { createPledge as apiCreatePledge, updatePledge as apiUpdatePledge, deletePledge as apiDeletePledge } from '@/lib/backend-api';

interface PledgeCreateData {
  amount: string;
  task_description: string;
  evaluation_criterion: string;
  target_value: number;
  target_unit: string;
  deadline: string;
}

interface PledgeUpdateData {
  task_description?: string;
  target_value?: number;
  target_unit?: string;
  deadline?: string;
}

export async function createPledge(data: PledgeCreateData) {
  try {
    const pledge = await apiCreatePledge(data);
    revalidatePath('/pledges');
    return { success: true, data: pledge };
  } catch (error) {
    return { success: false, error: error instanceof Error ? error.message : 'Failed to create pledge' };
  }
}

export async function updatePledge(id: number, data: PledgeUpdateData) {
  try {
    const pledge = await apiUpdatePledge(id, data);
    revalidatePath('/pledges');
    revalidatePath(`/pledges/${id}`);
    return { success: true, data: pledge };
  } catch (error) {
    return { success: false, error: error instanceof Error ? error.message : 'Failed to update pledge' };
  }
}

export async function deletePledge(id: number) {
  try {
    await apiDeletePledge(id);
    revalidatePath('/pledges');
    return { success: true };
  } catch (error) {
    return { success: false, error: error instanceof Error ? error.message : 'Failed to delete pledge' };
  }
}
