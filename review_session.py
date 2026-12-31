"""Pure state for private, explicitly reviewed visual suggestions."""
import copy
from pathlib import Path
import nine
import vision

CATEGORY_NAMES = dict(person='人物', food='美食', nature='自然风景', city='城市建筑',
                      activity='活动运动', study_work='学习工作', home='居家', animal='动物',
                      milestone='纪念时刻', object='物品', unknown='不确定')


def asset_basis(project):
    return nine.digest((Path(project)/'assets.json').read_bytes())


class ReviewSession:
    """Nothing is accepted until the user marks the visible photo(s)."""
    def __init__(self, project, payload):
        self.project = Path(project)
        self.payload = copy.deepcopy(payload)
        self.basis = asset_basis(project)
        if payload.get('asset_basis') != self.basis:
            raise ValueError('照片清单已变化或建议来自旧版本，请重新识图。')
        vision.validate(project, payload)
        self.items = {x['id']: x for x in self.payload['items']}
        self.assets = {a['id']: a for a in nine.read(self.project/'assets.json')}
        if any(self.assets[i].get('exclude') for i in self.items):
            raise ValueError('建议包含已排除的照片，请重新识图。')
        self.decisions = {}
        for i, labels in payload.get('review_decisions', {}).items():
            if i not in self.items:
                raise ValueError('审核记录包含未知照片。')
            self.decide([i], labels)

    def check_current(self):
        if asset_basis(self.project) != self.basis:
            raise ValueError('照片清单已变化，请重新识图后再确认。')

    def candidates(self, state='all', category='all', search=''):
        query = search.casefold().strip()
        result = []
        for i, item in self.items.items():
            decided = i in self.decisions
            result_labels = self.decisions.get(i, item['labels'])
            if state == 'pending' and decided: continue
            if state == 'accepted' and (not decided or not result_labels): continue
            if state == 'skipped' and (not decided or result_labels): continue
            if category != 'all' and category not in item['labels']: continue
            a = self.assets[i]
            if query and query not in (i+' '+a['file']+' '+str(a.get('caption',''))).casefold(): continue
            result.append(i)
        return result

    def decide(self, ids, labels):
        ids = list(ids)
        if not ids or any(i not in self.items for i in ids):
            raise ValueError('请勾选有效照片。')
        if not isinstance(labels,list) or any(not isinstance(l,str) for l in labels) or len(labels)>3 or len(set(labels))!=len(labels) or any(l not in vision.LABELS or l=='unknown' for l in labels):
            raise ValueError('请选择 1–3 个有效类别，或明确暂不使用标签。')
        for i in ids: self.decisions[i] = list(labels)

    def accept_suggestions(self, ids):
        ids=list(ids)
        if not ids or any(i not in self.items or self.items[i]['labels']==['unknown'] for i in ids):
            raise ValueError('不确定照片必须手动分类或跳过。')
        for i in ids: self.decide([i], self.items[i]['labels'])

    def reset(self, ids):
        for i in ids: self.decisions.pop(i, None)

    def checkpoint(self):
        self.check_current()
        data=copy.deepcopy(self.payload)
        data['review_decisions']=copy.deepcopy(self.decisions)
        data['status']='pending human review; not applied'
        return data

    def approved_payload(self):
        self.check_current()
        out=copy.deepcopy(self.payload)
        out.pop('review_decisions',None)
        out['items']=[]
        for i,labels in self.decisions.items():
            if not labels: continue
            x=copy.deepcopy(self.items[i])
            if nine.digest((self.project/'images'/(i+'.png')).read_bytes())!=x['hash']:
                raise ValueError('照片内容已变化：'+i)
            if x['labels']!=labels:
                x['manual_edit']=True
            x['labels']=labels
            # Explicitly visually reviewed, not a model-calibrated probability.
            x['confidence']=1.0
            out['items'].append(x)
        if not out['items']: raise ValueError('还没有确认任何有效分类。')
        out['status']='explicitly reviewed; awaiting application'
        vision.validate(self.project,out)
        return out
