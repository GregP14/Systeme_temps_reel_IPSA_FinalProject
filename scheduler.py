import subprocess
import numpy as np
import pandas as pd

# ============================================================================
# STEP 1: WCET MEASUREMENT FOR TASK τ1
# ============================================================================

print("=" * 60)
print("STEP 1: Compilation and WCET Measurement")
print("=" * 60)

print("\nCompiling task1.c...")
subprocess.run(["gcc", "task1.c", "-o", "task1_exec.out"], check=True)

print("Executing task1 (500 measurements)...")
times = []

for i in range(500):
    # task1.c measures the time itself and prints the result
    result = subprocess.run(["./task1_exec.out"], capture_output=True, text=True, check=True)
    
    # Retrieve the time displayed by task1 (in microseconds)
    time_microseconds = float(result.stdout.strip())
    times.append(time_microseconds)

times = np.array(times) / 1000.0  # Convert microseconds -> milliseconds

# Statistics and results
print("\n=== Statistics for τ1 ===")
print(f"Min:  {np.min(times):.8f} ms")
print(f"Q1:   {np.percentile(times, 25):.8f} ms")
print(f"Q2:   {np.percentile(times, 50):.8f} ms")
print(f"Q3:   {np.percentile(times, 75):.8f} ms")
print(f"Max:  {np.max(times):.8f} ms")

# Calculate the deviation of values around the mean to determine measurement consistency. 
# Values are converted to ns for better precision (otherwise displays 0.0000).

C1 = np.max(times)
print(f"WCET (C1): {C1:.8f} ms")

# ============================================================================
# STEP 2: TASK SET DEFINITION AND FEASIBILITY CHECK
# ============================================================================


tasks = [
    (1, C1, 10),
    (2, 3, 10),
    (3, 2, 20),
    (4, 2, 20),
    (5, 2, 40),
    (6, 2, 40),
    (7, 3, 80)
]


# ============================================================================
# STEP 3: JOB GENERATION
# ============================================================================

print("\n" + "=" * 60)
print("STEP 2: Job Generation (Hyperperiod = 80 ms)")
print("=" * 60)

jobs = []
job_id = 0
for task_id, C, T in tasks:
    num_jobs = 80 // T
    for j in range(num_jobs):
        jobs.append({
            'id': job_id,
            'task': task_id,
            'release': j * T,
            'deadline': (j + 1) * T,
            'C': C
        })
        job_id += 1

print(f"\nTotal jobs generated: {len(jobs)}")

# ============================================================================
# STEP 4: NON-PREEMPTIVE SCHEDULING - GREEDY ALGORITHM
# ============================================================================

print("\n" + "=" * 60)
print("STEP 3: Non-Preemptive Scheduling (Minimize Waiting Time)")
print("=" * 60)

def schedule_non_preemptive(jobs_list, allow_tau5_miss=False):
    """
    Non-Preemptive Earliest Deadline First (EDF) Scheduling Algorithm:
    - At any given time, the available job with the closest deadline is selected.
    - Non-preemptive: Once a job starts, it runs until completion (C).
    - If no jobs are available, time advances to the next job's release time.
    """
    
    # Create a deep copy of the jobs list to preserve the original data
    remaining_jobs = [j.copy() for j in jobs_list]
    
    schedule = []
    current_time = 0
    
    while remaining_jobs:
        # 1. Filter jobs that have already been released at the current time
        available_jobs = [j for j in remaining_jobs if j['release'] <= current_time]
        
        if not available_jobs:
            # 2. Processor Idle: If no jobs are ready, jump time to the next available release
            current_time = min(j['release'] for j in remaining_jobs)
            continue
        
        # 3. Apply EDF Logic: Sort available jobs by deadline (ascending)
        # Ties are implicitly handled by their original order in the list
        available_jobs.sort(key=lambda x: x['deadline'])
        
        # Select the job with the highest priority (earliest deadline)
        job = available_jobs[0]
        
        # 4. Execute Job (Non-preemptive)
        start_time = current_time
        finish_time = start_time + job['C']
        
        # 5. Verify Deadline
        deadline_met = finish_time <= job['deadline']
        
        # Logic for Task 5: If allow_tau5_miss is True, we don't treat its miss as a failure
        is_tau5 = (job.get('task') == 5)
        is_legally_valid = deadline_met or (allow_tau5_miss and is_tau5)
        
        # 6. Record the execution details
        schedule.append({
            'job_id': job['id'],
            'task': job['task'],
            'release': job['release'],
            'start': start_time,
            'finish': finish_time,
            'deadline': job['deadline'],
            'C': job['C'],
            'waiting_time': start_time - job['release'],
            'response_time': finish_time - job['release'],
            'deadline_met': deadline_met,
            'is_valid': is_legally_valid
        })
        
        # 7. Update state for the next iteration
        current_time = finish_time
        remaining_jobs.remove(job)
        
    return schedule

# Generate normal schedule
print("\nGenerating schedule (no deadline misses allowed)...")
schedule_normal = schedule_non_preemptive(jobs, allow_tau5_miss=False)

# Check if all deadlines are met
all_met = all(s['deadline_met'] for s in schedule_normal)
print(f"All deadlines met: {all_met}")

# Calculate metrics
total_waiting = sum(s['waiting_time'] for s in schedule_normal)
max_time = max(s['finish'] for s in schedule_normal)
idle_time = 80 - sum(s['C'] for s in schedule_normal)

print(f"Total waiting time: {total_waiting:.6f} ms")
print(f"Total idle time: {idle_time:.6f} ms")
print(f"Schedule ends at: {max_time:.6f} ms")

# ============================================================================
# STEP 5: RELAXED SCHEDULE (τ5 CAN MISS DEADLINE)
# ============================================================================

print("\n" + "=" * 60)
print("STEP 4: Relaxed Schedule (τ5 allowed to miss deadline)")
print("=" * 60)

schedule_relaxed = schedule_non_preemptive(jobs, allow_tau5_miss=True)

total_waiting_relaxed = sum(s['waiting_time'] for s in schedule_relaxed)
tau5_misses = sum(1 for s in schedule_relaxed if s['task'] == 5 and not s['deadline_met'])

print(f"Total waiting time (relaxed): {total_waiting_relaxed:.6f} ms")
print(f"τ5 deadline misses: {tau5_misses}")

# ============================================================================
# STEP 6: GENERATE DETAILED TABLES
# ============================================================================

print("=" * 60)
print("STEP 5: Schedulability Analysis Table")
print("=" * 60)

# Create DataFrame for normal schedule
df_normal = pd.DataFrame(schedule_normal)
df_normal['Deadline Met'] = df_normal['deadline_met'].apply(lambda x: '✓' if x else '✗')

# Reorder columns
df_display = df_normal[['job_id', 'task', 'release', 'start', 'finish',
                        'deadline', 'waiting_time', 'response_time', 'Deadline Met']]

print("\n=== NORMAL SCHEDULE (No misses allowed) ===")
print(df_display.to_string(index=False))

# Create DataFrame for relaxed schedule
df_relaxed = pd.DataFrame(schedule_relaxed)
df_relaxed['Deadline Met'] = df_relaxed['deadline_met'].apply(lambda x: '✓' if x else '✗')

df_relaxed_display = df_relaxed[['job_id', 'task', 'release', 'start', 'finish',
                                  'deadline', 'waiting_time', 'response_time', 'Deadline Met']]

print("\n=== RELAXED SCHEDULE (τ5 can miss) ===")
print(df_relaxed_display.to_string(index=False))

# ============================================================================
# STEP 7: SUMMARY AND COMPLEXITY ANALYSIS
# ============================================================================

print("\n" + "=" * 60)
print("STEP 6: Summary and Complexity Analysis")
print("=" * 60)

print("\n=== ALGORITHM COMPLEXITY ===")
print("Greedy EDF-based scheduling:")
print("  - Sorting jobs: O(n log n), where n = number of jobs")
print("  - Scheduling loop: O(n²) in worst case")
print("  - Overall complexity: O(n²)")
print(f"  - For this system: n = {len(jobs)} jobs")
print(f"  - Number of tasks: 7")
print(f"  - Hyperperiod: 80 ms")

print("\n=== VERIFICATION ===")
missed_normal = sum(1 for s in schedule_normal if not s['deadline_met'])
missed_relaxed = sum(1 for s in schedule_relaxed if s['task'] != 5 and not s['deadline_met'])

print(f"Normal schedule: {missed_normal} deadline misses")
print(f"Relaxed schedule: {missed_relaxed} deadline misses (excluding τ5)")

print("\n" + "=" * 60)
print("SCHEDULING COMPLETE")
print("=" * 60)