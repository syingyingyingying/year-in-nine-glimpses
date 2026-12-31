"""Explicit, pinned, public model download for optional offline inference.

Run only when the user chooses to download the model. No inputs/photos are sent.
"""
from pathlib import Path
from urllib.request import urlopen,Request
import argparse
import hashlib
import os
import tempfile

MODEL='Xenova/siglip-base-patch16-224'
REVISION='4649052661e53c7000355844105f8a1792088239'
BASE=f'https://huggingface.co/{MODEL}/resolve/{REVISION}/'
FILES={
 'model_quantized.onnx':('onnx/model_quantized.onnx','9171eb00c38b9ec82f924877356d008b79e3285dbac7cd10965827bee30c9a99',210977441),
 'tokenizer.json':('tokenizer.json','4a17c975210be5ab4c36b47d8dae4eefb866dbfb1e676e394aad85dc30a3ae08',2398744),
 'preprocessor_config.json':('preprocessor_config.json','21ee046a8a52a65e5f9c177bf840bfb39ea66c9c54cf2760630efd58e0a3ec80',368),
 'tokenizer_config.json':('tokenizer_config.json','9a38d3c6b5e26fe5dcc607eda95e38d78d30d9291835bb9e8116e8174c1d4ba2',739)
}
def sha256(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1<<20),b''):h.update(block)
    return h.hexdigest()
def verify_file(path,digest,size):
    return path.is_file() and path.stat().st_size==size and sha256(path)==digest
def verify(directory):
    return all(verify_file(Path(directory)/name,digest,size) for name,(_,digest,size) in FILES.items())
def download(directory):
    root=Path(directory);root.mkdir(parents=True,exist_ok=True)
    for name,(remote,digest,size) in FILES.items():
        p=root/name
        if verify_file(p,digest,size):
            print(name,'already verified');continue
        if p.exists():raise ValueError('Existing file does not match pinned model; choose a different directory: '+name)
        fd,temp=tempfile.mkstemp(prefix='.ying-download-',dir=root)
        try:
            with os.fdopen(fd,'wb') as f,urlopen(Request(BASE+remote,headers={'User-Agent':'YING-offline-setup'}),timeout=60) as response:
                n=0
                for chunk in iter(lambda:response.read(1<<20),b''):
                    n+=len(chunk)
                    if n>size:raise ValueError('Downloaded file exceeds expected size')
                    f.write(chunk)
            if not verify_file(Path(temp),digest,size):raise ValueError('Download failed integrity check: '+name)
            if p.exists():raise ValueError('Destination changed during download')
            # Create only the newly requested file. Do not alter other files.
            os.rename(temp,p)
        finally:
            if Path(temp).exists():Path(temp).unlink()
        print(name,'verified')
    return verify(root)
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model_directory');parser.add_argument('--download',action='store_true')
    args=parser.parse_args()
    ok=download(args.model_directory) if args.download else verify(args.model_directory)
    print('Pinned model verified' if ok else 'Pinned model files missing or invalid; use --download explicitly.')
    raise SystemExit(0 if ok else 1)
if __name__=='__main__':main()
