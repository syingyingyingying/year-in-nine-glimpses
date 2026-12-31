"""Optional offline semantic classification with pinned SigLIP ONNX weights.

Inference alone only produces suggestions. It never uploads images or changes
the board plan. Raw sigmoid scores are similarities, not calibrated probabilities.
"""
from pathlib import Path
import argparse
import hashlib
import json
import math
import os
import time
import nine
import review
import vision
import setup_vision

MODEL = 'Xenova/siglip-base-patch16-224'
REVISION = '4649052661e53c7000355844105f8a1792088239'
WEIGHT_SHA = '9171eb00c38b9ec82f924877356d008b79e3285dbac7cd10965827bee30c9a99'
PROMPTS = {'person': ['This is a photo of a person.',
            'This is a photo of a group of people.',
            'This is a photo of a portrait.',
            'This is a photo of a selfie.'],
 'food': ['This is a photo of food.',
          'This is a photo of a meal.',
          'This is a photo of a dessert.',
          'This is a photo of a drink.'],
 'nature': ['This is a photo of a landscape.',
            'This is a photo of flowers.',
            'This is a photo of mountains or water.',
            'This is a photo of a forest.'],
 'city': ['This is a photo of a cityscape.',
          'This is a photo of a street.',
          'This is a photo of a building.',
          'This is a photo of architecture.'],
 'activity': ['This is a photo of a sporting event.',
              'This is a photo of people exercising.',
              'This is a photo of people playing a game.',
              'This is a photo of a live performance.'],
 'study_work': ['This is a photo of a classroom.',
                'This is a photo of a laboratory.',
                'This is a photo of a study desk.',
                'This is a photo of an office.'],
 'home': ['This is a photo of a living room.',
          'This is a photo of a bedroom.',
          'This is a photo of a home interior.',
          'This is a photo of an apartment.'],
 'animal': ['This is a photo of an animal.',
            'This is a photo of a pet.',
            'This is a photo of a bird.',
            'This is a photo of a dog or cat.'],
 'milestone': ['This is a photo of a graduation ceremony.',
               'This is a photo of a graduation cap and gown.',
               'This is a photo of a diploma.',
               'This is a photo of a formal ceremony.'],
 'object': ['This is a photo of an object.',
            'This is a photo of a personal accessory.',
            'This is a photo of a souvenir.',
            'This is a photo of a household item.'],
 'unknown': ['This is a photo of a screenshot.',
             'This is a photo of a text document.',
             'This is a photo of a blurry image.',
             'This is a photo of an abstract pattern.']}
MIN_MARGIN = 2.0

def model_hash(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1<<20),b''):h.update(block)
    return h.hexdigest()

class SiglipONNX:
    def __init__(self,directory,threads=2,verify=True):
        directory=Path(directory).resolve()
        self.directory=directory
        if not directory.is_dir():raise ValueError('Choose an existing local model directory; no automatic download.')
        for f in ('model_quantized.onnx','tokenizer.json','preprocessor_config.json'):
            if not (directory/f).is_file():raise ValueError('Missing local model file: '+f)
        if verify and not setup_vision.verify(directory):
            raise ValueError('Model files do not match the pinned hashes. No inference started.')
        try:
            import numpy as np
            import onnxruntime as ort
            from tokenizers import Tokenizer
        except ImportError as e:
            raise RuntimeError('Optional offline model dependencies are absent; see LOCAL.md for isolated setup.') from e
        self.np=np
        # Disable optional runtime telemetry before opening any private-image inference session.
        ort.disable_telemetry_events()
        opts=ort.SessionOptions();opts.intra_op_num_threads=max(1,min(4,int(threads)));opts.inter_op_num_threads=1
        self.session=ort.InferenceSession(str(directory/'model_quantized.onnx'),sess_options=opts,providers=['CPUExecutionProvider'])
        self.inputs={i.name:i for i in self.session.get_inputs()}
        self.outputs={o.name:o for o in self.session.get_outputs()}
        if not {'input_ids','pixel_values'}<=self.inputs.keys() or 'logits_per_image' not in self.outputs:
            raise ValueError('Unexpected ONNX graph; use the documented pinned model.')
        unexpected=set(self.inputs)-{'input_ids','pixel_values','attention_mask'}
        if unexpected:raise ValueError('Unsupported model inputs: '+str(unexpected))
        processor=json.loads((directory/'preprocessor_config.json').read_text(encoding='utf8'))
        if processor.get('size')!={'height':224,'width':224} or processor.get('image_mean')!=[.5,.5,.5] or processor.get('image_std')!=[.5,.5,.5]:
            raise ValueError('Unexpected preprocessing config')
        self.tokenizer=Tokenizer.from_file(str(directory/'tokenizer.json'))
        self.tokenizer.enable_truncation(max_length=64)
        self.tokenizer.enable_padding(length=64,pad_id=1,pad_token='</s>',direction='right')
        self.labels=[label for label,phrases in PROMPTS.items() for _ in phrases]
        enc=self.tokenizer.encode_batch([p for phrases in PROMPTS.values() for p in phrases],add_special_tokens=True)
        self.ids=np.asarray([x.ids for x in enc],dtype=np.int64)
        self.mask=np.asarray([x.attention_mask for x in enc],dtype=np.int64)
        if self.ids.shape!=(len(self.labels),64):raise ValueError('Unexpected token sequence shape')
        for x in self.ids:
            if 1 not in x:raise ValueError('Unexpected SigLIP EOS/padding token')
    def classify(self,images):
        np=self.np
        pixels=np.stack([(np.asarray(im.convert('RGB').resize((224,224),nine.Image.Resampling.BICUBIC),dtype=np.float32)/127.5-1).transpose(2,0,1) for im in images])
        data={'input_ids':self.ids,'pixel_values':pixels}
        if 'attention_mask' in self.inputs:data['attention_mask']=self.mask
        logits=self.session.run(['logits_per_image'],data)[0]
        if logits.shape!=(len(images),len(self.labels)):raise ValueError('Unexpected score matrix')
        if not np.isfinite(logits).all():raise ValueError('Nonfinite model outputs')
        scores=1/(1+np.exp(-np.clip(logits,-40,40)))
        return [{label:float(max(row[i] for i,l in enumerate(self.labels) if l==label)) for label in PROMPTS} for row in scores]

def decide(scores,margin=MIN_MARGIN):
    if set(scores)!=set(PROMPTS) or any(not isinstance(v,(int,float)) or not math.isfinite(v) or not 0<=v<=1 for v in scores.values()):
        raise ValueError('invalid classifier score map')
    if not 0<=margin<=10:raise ValueError('margin must be 0–10')
    ranked=sorted(scores,key=lambda k:(-scores[k],k))
    lead,second=ranked[:2]
    def logit(p):return math.log(max(1e-15,p)/max(1e-15,1-p))
    gap=logit(scores[lead])-logit(scores[second])
    if lead=='unknown' or gap<margin or scores[lead]<1e-7:
        return ['unknown'],0.
    # The model score is not a calibrated probability. Route only the top label
    # after the conservative margin check; explicit human approval is required.
    return [lead],min(.99,.60+.39*(1-math.exp(-gap/4)))

def predict(project,backend,*,margin=MIN_MARGIN,batch=4,refresh=False,progress=None):
    root=Path(project)
    basis=nine.digest((root/'assets.json').read_bytes())
    initial=nine.read(root/'assets.json')
    selected=[a for a in initial if not a.get('exclude') and (refresh or not a.get('visual_annotation'))]
    if not selected:raise ValueError('No eligible unlabelled photos; keep existing labels or explicitly request refresh.')
    if not 1<=batch<=16:raise ValueError('batch must be 1–16')
    results=[]
    for start in range(0,len(selected),batch):
        part=selected[start:start+batch];images=[]
        for a in part:
            if nine.digest((root/'images'/(a['id']+'.png')).read_bytes())!=a['hash']:raise ValueError('Changed photo: '+a['id'])
            # Read normalized images with user-specified redactions; never modify originals.
            images.append(review.load_photo(root,a))
        outputs=backend.classify(images)
        if len(outputs)!=len(part):raise ValueError('classifier result count mismatch')
        for a,scores in zip(part,outputs):
            labels,confidence=decide(scores,margin)
            results.append(dict(id=a['id'],hash=a['hash'],labels=labels,confidence=round(confidence,4),
                                scores={k:float(f'{v:.8g}') for k,v in scores.items()}))
        if progress:progress(len(results),len(selected))
    # Detect source changes during inference before releasing suggestions.
    if basis!=nine.digest((root/'assets.json').read_bytes()) or initial!=nine.read(root/'assets.json'):raise ValueError('Photos changed during inference; rerun on current project.')
    payload=dict(format=vision.FORMAT,asset_basis=basis,model=MODEL,revision=REVISION,score_kind='uncalibrated sigmoid image-text similarity',
                 margin=margin,status='pending human review; not applied',items=results)
    vision.validate(root,payload)
    return payload

def run(project,model_directory,output,*,margin=MIN_MARGIN,batch=4,threads=2,refresh=False,progress=None):
    out=Path(output)
    if out.exists():raise ValueError('Choose a new output filename; existing labels are never overwritten.')
    backend=SiglipONNX(model_directory,threads)
    payload=predict(project,backend,margin=margin,batch=batch,refresh=refresh,progress=progress)
    with out.open('x',encoding='utf8') as f:json.dump(payload,f,ensure_ascii=False,indent=2)
    return payload

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('project');p.add_argument('model_directory');p.add_argument('output')
    p.add_argument('--margin',type=float,default=MIN_MARGIN)
    p.add_argument('--batch',type=int,default=4);p.add_argument('--threads',type=int,default=2)
    p.add_argument('--refresh',action='store_true',help='also generate suggestions for previously reviewed photos; no existing labels are changed')
    a=p.parse_args();t=time.monotonic()
    result=run(a.project,a.model_directory,a.output,margin=a.margin,batch=a.batch,threads=a.threads,refresh=a.refresh,
               progress=lambda i,n:print(f'{i}/{n}',flush=True))
    counts=sum(x['labels']!=['unknown'] for x in result['items'])
    print(f'{counts}/{len(result["items"])} accepted as suggestions; {len(result["items"])-counts} unknown; elapsed {time.monotonic()-t:.1f}s')
    print('Review and approve separately; no project plan changed.')

if __name__=='__main__':main()
