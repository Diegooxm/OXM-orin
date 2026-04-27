import pickle, os, uuid
import numpy as np
import onnxruntime
import insightface
from insightface.app import FaceAnalysis

DB_PATH   = '/app/face_db.pkl'
THRESHOLD = 0.45

class FaceReID:
    def __init__(self):
        preferred = ['CUDAExecutionProvider', 'CPUExecutionProvider']
        available = onnxruntime.get_available_providers()
        providers = [p for p in preferred if p in available]

        self.app = FaceAnalysis(providers=providers)
        if 'CUDAExecutionProvider' in providers:
            self.app.prepare(ctx_id=0, det_size=(320, 320))
            print(f"FaceReID (GPU): det_size=320x320")
        else:
            self.app.prepare(ctx_id=-1, det_size=(160, 160))
            print(f"FaceReID (CPU): det_size=160x160")

        self.db = self._load_db()
        print(f"FaceReID: {len(self.db)} personas en DB")

    def _load_db(self):
        if os.path.exists(DB_PATH):
            with open(DB_PATH,'rb') as f:
                return pickle.load(f)
        return {}

    def _save_db(self):
        with open(DB_PATH,'wb') as f:
            pickle.dump(self.db, f)

    def _cosine(self, a, b):
        return float(np.dot(a,b) / (np.linalg.norm(a)*np.linalg.norm(b)+1e-6))

    def identify(self, frame):
        """Retorna lista de {person_uuid, bbox, conf, new}"""
        results = []
        faces = self.app.get(frame)
        for face in faces:
            emb = face.normed_embedding
            best_id, best_sim = None, 0.0
            for pid, stored_emb in self.db.items():
                sim = self._cosine(emb, stored_emb)
                if sim > best_sim:
                    best_sim, best_id = sim, pid
            if best_sim >= THRESHOLD:
                person_uuid = best_id
                is_new = False
            else:
                person_uuid = str(uuid.uuid4())[:8]
                self.db[person_uuid] = emb
                self._save_db()
                is_new = True
            bbox = face.bbox.astype(int).tolist()
            results.append({
                'person_uuid': person_uuid,
                'bbox': bbox,
                'similarity': round(best_sim, 3),
                'new': is_new
            })
        return results
