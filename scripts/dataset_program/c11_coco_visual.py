"""C11 frozen CLIP object-recognition pilot on actual COCO 2017 photos.

No image synthesis, no image redistribution, no metric goal or motion claim.
"""
import argparse
import hashlib
import io
import json
import zipfile
from collections import defaultdict
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

import numpy as np

MODEL="openai/clip-vit-base-patch32"
REVISION="8092f5b35a22023f7a822152e20837ac59cb91a3"
ANNOTATIONS="http://images.cocodataset.org/annotations/annotations_trainval2017.zip"
ANNOTATION_BYTES=252907541
ANNOTATION_SHA256="113a836d90195ee1f884e704da6304dfaaecff1f023f49b6ca93c4aaae470268"
IMAGES="http://images.cocodataset.org/zips/val2017.zip"
IMAGE_BYTES=815585330
IMAGE_SHA256="4f7e2ccb2866ec5041993c9cf2a952bbed69647b115d0f74da7ce8f4bef82f05"
CHECKSUM_SOURCE="https://github.com/tensorflow/datasets/blob/master/tensorflow_datasets/url_checksums/coco.txt"
CLASSES=("chair","couch","bed","dining table","toilet","tv")
PER_CLASS=12


def download_verified(url, target, expected_bytes, expected_sha):
    # Both the official HTTP archive and a candidate Google Cloud HTTPS
    # endpoint are allowed only with the independent frozen TFDS checksum.
    # Never disable TLS verification and never process unverified bytes.
    candidates=[url.replace("http://images.cocodataset.org/","https://storage.googleapis.com/images.cocodataset.org/"),url]
    failures=[]
    for source in candidates:
        try:
            digest=hashlib.sha256()
            count=0
            with urlopen(source,timeout=120) as stream, target.open("wb") as out:
                while True:
                    block=stream.read(1024*1024)
                    if not block:
                        break
                    count+=len(block)
                    if count>expected_bytes:
                        raise ValueError("archive exceeds pinned bytes")
                    digest.update(block)
                    out.write(block)
            if count!=expected_bytes or digest.hexdigest()!=expected_sha:
                raise ValueError("archive identity mismatch")
            return source
        except (OSError,ValueError,URLError) as exc:
            failures.append(f"{source}: {exc}")
            target.unlink(missing_ok=True)
    raise RuntimeError("Pinned archive acquisition failed: "+"; ".join(failures))


def select(annotations):
    """Fixed balanced subset, unique images, CC BY/SA, no annotated person."""
    categories={c["id"]:c["name"] for c in annotations["categories"]}
    images={i["id"]:i for i in annotations["images"]}
    labels=defaultdict(set)
    for a in annotations["annotations"]:
        labels[a["image_id"]].add(categories[a["category_id"]])
    selected=[]
    for category in CLASSES:
        eligible=[]
        for image_id,image in images.items():
            present=labels[image_id]
            if (image["license"] in (4,5) and "person" not in present
                    and present.intersection(CLASSES)=={category}):
                eligible.append(image)
        # Deterministic pseudorandom order independent of image content and predictions.
        eligible.sort(key=lambda i:hashlib.sha256(f"dynnav-c11-v1:{i['id']}".encode()).hexdigest())
        if len(eligible)<PER_CLASS:
            raise ValueError(f"insufficient eligible images for {category}: {len(eligible)}")
        selected.extend((category,i) for i in eligible[:PER_CLASS])
    if len({i["id"] for _,i in selected})!=len(selected):
        raise ValueError("duplicate selected image")
    return selected


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",required=True,type=Path)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    import torch
    from PIL import Image
    from transformers import CLIPImageProcessor, CLIPModel, CLIPProcessor, CLIPTokenizer

    torch.set_num_threads(2)
    import tempfile
    temp=tempfile.TemporaryDirectory()
    annotation_path=Path(temp.name)/"annotations.zip"
    image_path=Path(temp.name)/"val2017.zip"
    annotation_source=download_verified(ANNOTATIONS,annotation_path,ANNOTATION_BYTES,ANNOTATION_SHA256)
    with zipfile.ZipFile(annotation_path) as archive:
        ann=archive.read("annotations/instances_val2017.json")
    data=json.loads(ann)
    selected=select(data)
    manifest={"annotation_url":annotation_source,"annotation_archive_sha256":ANNOTATION_SHA256,
              "image_archive_sha256":IMAGE_SHA256,"independent_checksum_source":CHECKSUM_SOURCE,
              "annotation_member_sha256":hashlib.sha256(ann).hexdigest(),
              "model":MODEL,"revision":REVISION,"classes":CLASSES,"per_class":PER_CLASS,
              "terms":"https://cocodataset.org/dataset/termsofuse.htm",
              "selection":[dict(category=c,image_id=i["id"],file_name=i["file_name"],
                               license_id=i["license"],flickr_url=i.get("flickr_url"))
                           for c,i in selected]}
    # Acquisition provenance is retained before model evaluation; archives
    # are checked against independent published TFDS checksums.
    (args.out/"selection.json").write_text(json.dumps(manifest,indent=2)+"\n")
    del ann,data
    manifest["image_archive_url"]=download_verified(IMAGES,image_path,IMAGE_BYTES,IMAGE_SHA256)
    (args.out/"selection.json").write_text(json.dumps(manifest,indent=2)+"\n")
    image_archive=zipfile.ZipFile(image_path)
    model=CLIPModel.from_pretrained(MODEL,revision=REVISION).eval()
    processor=CLIPProcessor(
        tokenizer=CLIPTokenizer.from_pretrained(MODEL,revision=REVISION),
        image_processor=CLIPImageProcessor.from_pretrained(MODEL,revision=REVISION),
    )
    prompts=["a photo of a "+c for c in CLASSES]
    rows=[]
    for offset in range(0,len(selected),6):
        batch=selected[offset:offset+6]
        frames=[]
        digests=[]
        for _category,image in batch:
            filename=image["file_name"]
            if filename!=f"{image['id']:012d}.jpg":
                raise ValueError("unexpected source filename")
            member="val2017/"+filename
            if image_archive.getinfo(member).file_size>20_000_000:
                raise ValueError("oversized image member")
            content=image_archive.read(member)
            with Image.open(io.BytesIO(content)) as im:
                if im.size!=(image["width"],image["height"]):
                    raise ValueError("image geometry mismatch")
                frames.append(im.convert("RGB"))
            digests.append(hashlib.sha256(content).hexdigest())
        inputs=processor(text=prompts,images=frames,return_tensors="pt",padding=True)
        with torch.inference_mode():
            logits=model(**inputs).logits_per_image.cpu().numpy()
        if logits.shape!=(len(batch),len(CLASSES)) or not np.isfinite(logits).all():
            raise ValueError("invalid inference output")
        for (category,image),digest,scores in zip(batch,digests,logits, strict=False):
            rank=np.argsort(-scores,kind="stable")
            rows.append(dict(image_id=image["id"],source_sha256=digest,category=category,
                             predicted=CLASSES[int(rank[0])],
                             target_rank=int(np.where(rank==CLASSES.index(category))[0][0])+1,
                             logits=scores.tolist()))
        (args.out/"partial_predictions.json").write_text(json.dumps(rows,indent=2,allow_nan=False)+"\n")
    metrics={c:{"n":sum(r["category"]==c for r in rows),
                "top1":sum(r["category"]==c and r["target_rank"]==1 for r in rows)/PER_CLASS}
             for c in CLASSES}
    result=dict(passed=len(rows)==len(CLASSES)*PER_CLASS,scope="actual labeled photos; frozen CLIP recognition only",
                physical_robot_trials=0,model_train_test_overlap_unknown=True,
                original_c11_waypoint_planner_executed=False,metric_goal_validation=False,
                source_manifest=manifest,top1_accuracy=sum(r["target_rank"]==1 for r in rows)/len(rows),
                top3_accuracy=sum(r["target_rank"]<=3 for r in rows)/len(rows),
                random_expected_top1=1/len(CLASSES),per_class=metrics,predictions=rows)
    (args.out/"c11_coco.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k not in ("source_manifest","predictions")}))
    image_archive.close()
    temp.cleanup()
    return 0 if result["passed"] else 1


if __name__=="__main__":
    raise SystemExit(main())
