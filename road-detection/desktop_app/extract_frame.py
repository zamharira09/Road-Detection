import sys
import os
import argparse
import cv2

def main():
    parser = argparse.ArgumentParser(description="Extract a specific frame from an annotated video")
    parser.add_argument("--video", required=True, help="Path to video file")
    parser.add_argument("--frame", type=int, default=0, help="Frame number to extract")
    parser.add_argument("--output", required=True, help="Destination jpg path")
    args = parser.parse_args()

    if not os.path.exists(args.video):
        print(f"Error: Video not found: {args.video}", file=sys.stderr)
        sys.exit(1)

    cap = cv2.VideoCapture(args.video)
    if not cap.isOpened():
        print(f"Error: Cannot open video: {args.video}", file=sys.stderr)
        sys.exit(2)

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    target_frame = max(0, min(args.frame, total_frames - 1)) if total_frames > 0 else 0

    cap.set(cv2.CAP_PROP_POS_FRAMES, target_frame)
    ret, frame = cap.read()
    if not ret:
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        ret, frame = cap.read()

    cap.release()

    if ret and frame is not None:
        os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
        cv2.imwrite(args.output, frame, [cv2.IMWRITE_JPEG_QUALITY, 90])
        print(f"SUCCESS: Extracted frame {target_frame} to {args.output}")
        sys.exit(0)
    else:
        print(f"Error: Failed to read frame {target_frame}", file=sys.stderr)
        sys.exit(3)

if __name__ == "__main__":
    main()
