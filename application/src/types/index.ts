export interface User {
  id: string;
  email: string;
  name: string;
  whoopUserId?: string;
  createdAt: Date;
  updatedAt: Date;
}

export interface Pledge {
  id: string;
  userId: string;
  amount: number;
  task: string;
  deadline: Date;
  status: 'active' | 'completed' | 'failed' | 'cancelled';
  evaluationCriterion: EvaluationCriterion;
  createdAt: Date;
  updatedAt: Date;
}

export interface PledgeEvaluation {
  id: string;
  pledgeId: string;
  status: 'pending' | 'completed' | 'failed';
  evaluatedAt: Date;
  notes?: string;
}

export type EvaluationCriterion = 
  | 'running_distance'
  | 'running_time'
  | 'cycling_distance'
  | 'cycling_time'
  | 'strength_sessions'
  | 'sleep_hours'
  | 'recovery_score'
  | 'workout_sessions';

export interface WhoopData {
  userId: string;
  workouts: Workout[];
  recovery: Recovery[];
  sleep: Sleep[];
  lastSync: Date;
}

export interface Workout {
  id: string;
  userId: string;
  startTime: Date;
  endTime: Date;
  sport: string;
  strain: number;
  calories: number;
  distance?: number;
  duration: number;
}

export interface Recovery {
  id: string;
  userId: string;
  date: Date;
  score: number;
  restingHeartRate: number;
  hrv: number;
}

export interface Sleep {
  id: string;
  userId: string;
  startTime: Date;
  endTime: Date;
  duration: number;
  efficiency: number;
  score: number;
}
