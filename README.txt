
Final Assessment - Data Engineering intern
Files included:
- src_main.py : ETL script to merge user_referrals with related tables and produce final_cleaned.csv
- Dockerfile : Build image that runs the ETL
- data/ : folder containing source CSVs (do not include sensitive credentials)
- output/ : contains final_cleaned.csv, data_profiling_summary.csv, data_dictionary.xlsx

How to run locally:
1. Place CSV files in a folder 'data' alongside src_main.py
2. python src_main.py  (output will be saved to /output/final_cleaned.csv)

Docker:
docker build -t final_assessment .
docker run --rm -v $(pwd)/output:/output final_assessment
