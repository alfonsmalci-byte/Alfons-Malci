"""QA only: inspect ordered APK local-record and central-directory bytes."""
import hashlib
import json
import struct
import sys
import zipfile

def window(stream, offset, length):
    stream.seek(offset)
    h = hashlib.sha256()
    remaining = length
    while remaining:
        data = stream.read(min(remaining, 1 << 20))
        if not data:
            raise ValueError("truncated APK")
        h.update(data)
        remaining -= len(data)
    return h.hexdigest()

def index(path):
    with open(path, "rb") as stream, zipfile.ZipFile(stream) as z:
        records = z.infolist()
        result = []
        for i, record in enumerate(records):
            end = records[i+1].header_offset if i+1 < len(records) else z.start_dir
            count = end - record.header_offset
            assert count > 0
            stream.seek(record.header_offset)
            head = stream.read(30)
            assert head[:4] == b"PK\x03\x04"
            a, b = struct.unpack_from("<HH", head, 26)
            data_offset = record.header_offset + 30 + a + b
            assert data_offset + record.compress_size <= end
            result.append([record.filename, record.header_offset, count,
                           window(stream, record.header_offset, count),
                           window(stream, data_offset, record.compress_size),
                           record.compress_size, record.file_size, record.CRC])
        stream.seek(0, 2)
        return {"entries":result,"directory":[z.start_dir,window(stream,z.start_dir,stream.tell()-z.start_dir)]}
if __name__ == "__main__":
    apk = sys.argv[1]
    result = index(apk)
    if len(sys.argv) == 2:
        print(json.dumps(result,ensure_ascii=True,separators=(",",":")))
    else:
        with open(sys.argv[2], encoding="utf-8") as stream:
            other = json.load(stream)
        ours, theirs = result["entries"], other["entries"]
        assert [x[0] for x in ours] == [x[0] for x in theirs], "different entry name order"
        count = 0
        for a,b in zip(ours,theirs):
            if a[2:] == b[2:]:
                continue
            count += 1
            print("LUNA_BUILD_RECORD_DIFFERENCE",json.dumps([a,b],ensure_ascii=True,separators=(",",":")))
        print("LUNA_BUILD_DIFF_SUMMARY",count,len(ours),result["directory"],other["directory"])
