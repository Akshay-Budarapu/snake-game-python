# Troubleshooting

- **`No module named 'pygame'`**: Activate your virtual environment and run `pip install -r requirements.txt`.
- **No audio / mixer error on headless or muted systems**: Audio failures are caught automatically; the game continues silently.
- **Corrupted `high_score.json`**: Automatically backed up to `high_score.json.bak` and reset to `0`.
