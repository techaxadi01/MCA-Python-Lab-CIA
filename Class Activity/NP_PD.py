import numpy as np
import pandas as pd


arr = np.array([1, 2, 3])
df = pd.DataFrame({"numbers": arr})

print("NumPy:", arr, "| sum:", arr.sum())
print("Pandas:\n", df)


# NumPy: Store marks
marks = np.array([78, 85, 92, 67, 88])

# NumPy calculations
print("Marks:", marks)
print("Average Marks:", np.mean(marks))
print("Highest Marks:", np.max(marks))
print("Lowest Marks:", np.min(marks))


# Pandas: Create student dataframe
data = {
    "Name": ["Rahul", "Priya", "Amit", "Sneha", "Rohan"],
    "Marks": [78, 85, 92, 67, 88],
    "Attendance": [85, 92, 95, 76, 89]
}

df = pd.DataFrame(data)

print("\nStudent Data:")
print(df)

# Pandas calculations
print("\nAverage Marks:", df["Marks"].mean())
print("Average Attendance:", df["Attendance"].mean())

# Find students with marks above 80
print("\nStudents scoring above 80:")
print(df[df["Marks"] > 80])
