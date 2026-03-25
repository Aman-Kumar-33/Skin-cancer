# split_model.py
import os

def split_file(filepath, chunk_size_mb=50):
    """Splits a large file into smaller chunks."""
    chunk_size = chunk_size_mb * 1024 * 1024
    
    if not os.path.exists(filepath):
        print(f"Error: {filepath} not found!")
        return

    print(f"Splitting {filepath} into {chunk_size_mb}MB chunks...")
    
    with open(filepath, 'rb') as infile:
        chunk_num = 0
        while True:
            chunk_data = infile.read(chunk_size)
            if not chunk_data:
                break
                
            chunk_name = f"{filepath}.part{chunk_num}"
            with open(chunk_name, 'wb') as outfile:
                outfile.write(chunk_data)
            
            print(f"Created {chunk_name}")
            chunk_num += 1
            
    print("✅ Splitting complete! You can now push the .part files to GitHub.")

# Update this path if your model is named differently!
split_file('model/best_model.pth')