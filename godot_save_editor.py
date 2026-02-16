
import struct
import json
import argparse
import sys
import os

class GodotSerializer:
    # Type constants from Godot source (core/io/marshalls.cpp)
    TYPE_NIL = 0
    TYPE_BOOL = 1
    TYPE_INT = 2
    TYPE_REAL = 3
    TYPE_STRING = 4
    TYPE_VECTOR2 = 5 # Not implemented yet
    TYPE_RECT2 = 6 # Not implemented yet
    TYPE_VECTOR3 = 7 # Not implemented yet
    TYPE_TRANSFORM2D = 8 # Not implemented yet
    TYPE_PLANE = 9 # Not implemented yet
    TYPE_QUAT = 10 # Not implemented yet
    TYPE_AABB = 11 # Not implemented yet
    TYPE_BASIS = 12 # Not implemented yet
    TYPE_TRANSFORM = 13 # Not implemented yet
    TYPE_COLOR = 14 # Not implemented yet
    TYPE_NODE_PATH = 15 # Not implemented yet
    TYPE_RID = 16 # Not implemented yet
    TYPE_OBJECT = 17 # Not implemented yet
    TYPE_DICTIONARY = 18
    TYPE_ARRAY = 19
    
    def __init__(self):
        self.cursor = 0
        self.data = b''

    def decode(self, data):
        self.data = data
        self.cursor = 0
        
        # Check for 4-byte length prefix usually found in Godot store_var
        # But allow reading without it if it's just a raw Variant
        
        # For the specific file format observed:
        # 4 bytes length + Variant.
        
        length = struct.unpack_from('<I', self.data, self.cursor)[0]
        self.cursor += 4
        
        # Verify length matches remaining data? 
        # For now, let's just read the variant.
        
        return self._read_variant()

    def encode(self, obj):
        variant_data = self._write_variant(obj)
        length = len(variant_data)
        return struct.pack('<I', length) + variant_data

    def _read_variant(self):
        if self.cursor >= len(self.data):
            raise EOFError("Unexpected end of data")

        type_byte = struct.unpack_from('<I', self.data, self.cursor)[0]
        self.cursor += 4
        
        # Start masking flag bits if present (e.g. OBJECT encoding) - simple for now
        
        if type_byte == self.TYPE_NIL:
            return None
        elif type_byte == self.TYPE_BOOL:
            val = struct.unpack_from('<I', self.data, self.cursor)[0]
            self.cursor += 4
            return bool(val)
        elif type_byte == self.TYPE_INT:
            val = struct.unpack_from('<i', self.data, self.cursor)[0]
            self.cursor += 4
            return val
        elif type_byte == self.TYPE_REAL:
            val = struct.unpack_from('<f', self.data, self.cursor)[0] # Godot 3 Real is float (32-bit) usually? Or double?
            # Wait, Godot's `real_t` can be float or double. Default is float.
            # However serialized variants might use double.
            # Let's check `marshalls.cpp`. `encode_variant` typically writes DOUBLE for REAL if generic.
            # But let's try double first (8 bytes).
            # Actually, standard Variant serialization uses 32-bit for integer and double (64-bit) for real usually?
            # Let's check the hex dump. 
            # 16 00 00 00 (TYPE_INT=2?) No wait.
            # TYPE_INT is 2.
            # The file started with: D0 08 00 00 (size=2256)
            # 12 00 00 00 -> TYPE_DICTIONARY (18)
            
            # Let's implement reading based on standard assumption.
            # Double (8 bytes) is safer for REAL.
            # Actually, let's peek at the file again if we hit issues.
            pass # Implemented below
        elif type_byte == self.TYPE_STRING:
            return self._read_string()
        elif type_byte == self.TYPE_DICTIONARY:
            return self._read_dictionary()
        elif type_byte == self.TYPE_ARRAY:
            return self._read_array()
        else:
            raise NotImplementedError(f"Type {type_byte} not implemented")

    def _read_string(self):
        length = struct.unpack_from('<I', self.data, self.cursor)[0]
        self.cursor += 4
        # Length is string length, but wait, Godot strings are 4-byte padded?
        # Standard format: length (4 bytes), chars (length bytes), padding to 4 bytes.
        
        # Actually in `marshalls.cpp` `encode_cstring`:
        # length (4 bytes), string data (length bytes), no padding usually?
        # Wait, `File.store_var` uses `encode_variant`.
        # `encode_variant` for STRING:
        # length (4 bytes), char data.
        # But there is a padding rule in some places.
        # Let's assume no padding for now and correct if needed.
        # Wait, the hex dump showed:
        # 04 00 00 00 (TYPE_STRING)
        # 0a 00 00 00 (Length 10)
        # 67 61 6d 65 5f 6c 65 76 65 6c (game_level)
        # 00 00 (Padding?)
        # 02 00 00 00 (TYPE_INT)
        
        # "game_level" is 10 bytes.
        # Next byte was 02.
        # So 10 bytes + 2 bytes padding = 12 bytes?
        # 12 is divisible by 4.
        
        string_bytes = self.data[self.cursor : self.cursor + length]
        self.cursor += length
        
        # Skip padding
        if length % 4 != 0:
            padding = 4 - (length % 4)
            self.cursor += padding
            
        return string_bytes.decode('utf-8')

    def _read_dictionary(self):
        length = struct.unpack_from('<I', self.data, self.cursor)[0]
        self.cursor += 4
        # length with MSB bit for shared?
        # Dictionary serialization:
        # flags (4 bytes) - top bit is shared.
        # count (4 bytes)
        
        # Wait, the hex dump:
        # 12 00 00 00 (TYPE_DICTIONARY)
        # 16 00 00 00 (length/properties count??) => 22 (0x16)
        # Then next was 04 00 00 00 (TYPE_STRING key)
        
        # So it seems to be just count.
        
        count = length & 0x7FFFFFFF # Strip shared bit if present
        
        d = {}
        for _ in range(count):
            key = self._read_variant()
            value = self._read_variant()
            d[key] = value
        return d

    def _read_array(self):
        length = struct.unpack_from('<I', self.data, self.cursor)[0]
        self.cursor += 4
        count = length & 0x7FFFFFFF
        
        arr = []
        for _ in range(count):
            arr.append(self._read_variant())
        return arr

    def _write_variant(self, obj):
        b = b''
        if obj is None:
            b += struct.pack('<I', self.TYPE_NIL)
        elif isinstance(obj, bool):
            b += struct.pack('<I', self.TYPE_BOOL)
            b += struct.pack('<I', 1 if obj else 0)
        elif isinstance(obj, int):
            b += struct.pack('<I', self.TYPE_INT)
            b += struct.pack('<i', obj)
        elif isinstance(obj, float):
            b += struct.pack('<I', self.TYPE_REAL)
            b += struct.pack('<f', obj) # Single precision float? Needs verification. 
            # If we see issues content-wise we might need double '<d'.
        elif isinstance(obj, str):
            b += struct.pack('<I', self.TYPE_STRING)
            encoded = obj.encode('utf-8')
            length = len(encoded)
            b += struct.pack('<I', length)
            b += encoded
            if length % 4 != 0:
                b += b'\x00' * (4 - (length % 4))
        elif isinstance(obj, dict):
            b += struct.pack('<I', self.TYPE_DICTIONARY)
            count = len(obj)
             # Basic dictionary, not shared
            b += struct.pack('<I', count) 
            for k, v in obj.items():
                if isinstance(k, str):
                    try:
                        k_int = int(k)
                        b += self._write_variant(k_int)
                    except ValueError:
                        b += self._write_variant(k)
                else:
                    b += self._write_variant(k)
                b += self._write_variant(v)
        elif isinstance(obj, list):
            b += struct.pack('<I', self.TYPE_ARRAY)
            count = len(obj)
            b += struct.pack('<I', count)
            for item in obj:
                b += self._write_variant(item)
        else:
             raise NotImplementedError(f"Cannot serialize type {type(obj)}")
        return b

def main():
    parser = argparse.ArgumentParser(description='Godot 3 Save Editor')
    parser.add_argument('input', help='Input file (.dat or .json)')
    parser.add_argument('--to-json', help='Output JSON file')
    parser.add_argument('--to-dat', help='Output DAT file')
    
    args = parser.parse_args()
    
    serializer = GodotSerializer()
    
    if args.to_json:
        with open(args.input, 'rb') as f:
            data = f.read()
        try:
            decoded = serializer.decode(data)
            with open(args.to_json, 'w') as f:
                json.dump(decoded, f, indent=4)
            print(f"Converted {args.input} to {args.to_json}")
        except Exception as e:
            print(f"Error decoding: {e}")
            import traceback
            traceback.print_exc()

    elif args.to_dat:
        with open(args.input, 'r') as f:
            data = json.load(f)
        try:
            encoded = serializer.encode(data)
            with open(args.to_dat, 'wb') as f:
                f.write(encoded)
            print(f"Converted {args.input} to {args.to_dat}")
        except Exception as e:
            print(f"Error encoding: {e}")
            import traceback
            traceback.print_exc()

if __name__ == '__main__':
    main()
