
from memory import (
    create_memory_table,
    save_memory,
    get_all_memories,
    delete_memory
)

# Create database table
create_memory_table()

# Save sample memories
save_memory("I am learning Python.")
save_memory("I am building Nexora AI.")
save_memory("I am interested in Data Analytics.")

# Display memories
print("\nSaved Memories:")

for memory_id, memory in get_all_memories():
    print(memory_id, "-", memory)

# Delete one memory
# Uncomment the following line to test deletion:
# delete_memory(1)
