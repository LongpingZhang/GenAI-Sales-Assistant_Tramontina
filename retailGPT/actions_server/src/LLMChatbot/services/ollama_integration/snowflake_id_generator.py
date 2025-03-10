from snowflake.connector import SnowflakeConnection
import time

# CUrrently not used in other modules
class SnowflakeIDGenerator:
    def __init__(self, node_id: int):
        self.node_id = node_id
        self.sequence = 0
        self.timestamp_epoch = 1609459200000  # Define your own custom epoch (e.g., 2021-01-01)
        
    def _generate_id(self):
        timestamp = int(time.time() * 1000)  # Milliseconds
        snowflake_id = (timestamp - self.timestamp_epoch) << 22 | (self.node_id << 12) | self.sequence
        self.sequence = (self.sequence + 1) & 0xFFF  # Increment sequence number (12 bits)
        return snowflake_id
    
SnowflakeIDGenerator = SnowflakeIDGenerator(node_id=1)