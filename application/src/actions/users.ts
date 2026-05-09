'use server';

/**
 * Server Actions for user mutations.
 * These functions run on the server and can be called from Client Components.
 */

import { revalidatePath } from 'next/cache';
import { updateUser as apiUpdateUser } from '@/lib/backend-api';

interface UserUpdateData {
  username?: string;
  email?: string;
}

export async function updateUser(id: number, data: UserUpdateData) {
  try {
    const user = await apiUpdateUser(id, data);
    revalidatePath('/users');
    revalidatePath(`/users/${id}`);
    revalidatePath('/settings');
    return { success: true, data: user };
  } catch (error) {
    return { success: false, error: error instanceof Error ? error.message : 'Failed to update user' };
  }
}
