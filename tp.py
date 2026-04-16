from ortools.sat.python import cp_model
import json

# Load data
with open('rooms.json') as f:
    rooms_data = json.load(f)

with open('subjects.json') as f:
    subjects_data = json.load(f)

# Extract rooms
rooms = [r['num'] for r in rooms_data['Informatique']]

# Extract classes and subjects
classes = []
class_subjects = {}

for niveau, sems in subjects_data['niveau'].items():
    for sem, content in sems.items():
        cname = f"L{niveau}_{sem}"
        subs = [s for s in content.get('subjects', []) if s.get('code')]
        classes.append(cname)
        class_subjects[cname] = subs

# Model
model = cp_model.CpModel()
days = range(6)
periods = range(5)

# Decision variables
x = {}
for c in classes:
    for s in class_subjects[c]:
        for r in rooms:
            for d in days:
                for p in periods:
                    x[(c, s['code'], r, d, p)] = model.NewBoolVar("x")

# Constraint 1: class conflict
for c in classes:
    for d in days:
        for p in periods:
            model.Add(sum(
                x[(c, s['code'], r, d, p)]
                for s in class_subjects[c]
                for r in rooms
            ) <= 1)

# Constraint 2: subject once
for c in classes:
    for s in class_subjects[c]:
        model.Add(sum(
            x[(c, s['code'], r, d, p)]
            for r in rooms
            for d in days
            for p in periods
        ) == 1)

# Constraint 3: room conflict
for r in rooms:
    for d in days:
        for p in periods:
            model.Add(sum(
                x[(c, s['code'], r, d, p)]
                for c in classes
                for s in class_subjects[c]
            ) <= 1)

# Constraint 4: teacher conflict
def get_teacher(subject):
    return tuple(subject.get("Course Lecturer", []))

for d in days:
    for p in periods:
        teacher_map = {}
        for c in classes:
            for s in class_subjects[c]:
                teacher = get_teacher(s)
                if teacher not in teacher_map:
                    teacher_map[teacher] = []
                for r in rooms:
                    teacher_map[teacher].append(x[(c, s['code'], r, d, p)])
        for vars in teacher_map.values():
            model.Add(sum(vars) <= 1)

# Objective
weights = {0:10, 1:10, 2:5, 3:2, 4:1}

model.Maximize(sum(
    weights[p] * x[(c, s['code'], r, d, p)]
    for c in classes
    for s in class_subjects[c]
    for r in rooms
    for d in days
    for p in periods
))

# Solve
solver = cp_model.CpSolver()
solver.Solve(model)