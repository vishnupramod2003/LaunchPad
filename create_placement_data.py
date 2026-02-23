import pandas as pd

# The exact data for your 5 college branches across two years
data = {
    "Year": [2024, 2024, 2024, 2024, 2024, 2025, 2025, 2025],
    "Branch Code": ["CSE", "EEE", "ECE", "AIDS", "MCA", "CSE", "AIDS", "ECE"],
    "Branch Name": [
        "Computer Science and Engineering", 
        "Electrical and Electronics Engineering", 
        "Electronics and Communications Engineering", 
        "Artificial Intelligence and Data Science", 
        "Master of Computer Application",
        "Computer Science and Engineering",
        "Artificial Intelligence and Data Science",
        "Electronics and Communications Engineering"
    ],
    "Total Students": [120, 60, 90, 60, 60, 120, 60, 90],
    "Placed Students": [105, 40, 70, 55, 45, 112, 58, 75],
    "Highest Package": [15.5, 8.0, 10.0, 14.0, 9.0, 18.0, 15.0, 12.0],
    "Average Package": [6.5, 4.0, 5.0, 6.0, 5.5, 7.0, 6.5, 5.5]
}

# Create the DataFrame and save to Excel
df = pd.DataFrame(data)
df.to_excel("sample_placement_data.xlsx", index=False)

print("Excel file 'sample_placement_data.xlsx' created successfully!")