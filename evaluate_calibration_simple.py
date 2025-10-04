#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import pickle
import sys

def evaluate_calibration(filename='stereo_calibration.pkl'):
    print("="*60)
    print("  Stereo Calibration Evaluation Report")
    print("="*60)

    try:
        with open(filename, 'rb') as f:
            calib = pickle.load(f)

        baseline = calib.get('baseline', 0)
        focal_length = calib.get('focal_length', 0)
        reprojection_error = calib.get('reprojection_error', 0)
        img_size = calib.get('image_size', (0, 0))

        print(f"\nCalibration file: {filename}")
        print("-" * 60)
        print("Basic Parameters:")
        print("-" * 60)
        print(f"Image size:          {img_size[0]} x {img_size[1]} pixels")
        print(f"Baseline:            {baseline:.2f} mm")
        print(f"Focal length:        {focal_length:.2f} pixels")
        print(f"Reprojection error:  {reprojection_error:.4f} pixels")

        print("\n" + "-" * 60)
        print("Reprojection Error Evaluation:")
        print("-" * 60)

        if reprojection_error < 0.5:
            quality = "EXCELLENT (3 stars)"
            advice = "Quality is excellent, ready to use"
        elif reprojection_error < 1.0:
            quality = "VERY GOOD (2 stars)"
            advice = "Quality is good, recommended to use"
        elif reprojection_error < 1.5:
            quality = "ACCEPTABLE (1 star)"
            advice = "Usable but recommend re-calibration"
        else:
            quality = "POOR (0 stars)"
            advice = "Strongly recommend re-calibration"

        print(f"Quality level:       {quality}")
        print(f"Advice:              {advice}")

        print("\n" + "-" * 60)
        print("Baseline Evaluation:")
        print("-" * 60)

        expected_baseline = 850.0
        baseline_error = abs(baseline - expected_baseline) / expected_baseline * 100

        print(f"Expected baseline:   {expected_baseline:.2f} mm")
        print(f"Actual baseline:     {baseline:.2f} mm")
        print(f"Error:               {baseline_error:.2f}%")

        if baseline_error < 5:
            print(f"Assessment:          Very accurate")
        elif baseline_error < 10:
            print(f"Assessment:          Accurate")
        elif baseline_error < 20:
            print(f"Assessment:          Acceptable, but check recommended")
        else:
            print(f"Assessment:          Large deviation, may be incorrect")

        print("\n" + "-" * 60)
        print("Focal Length Evaluation:")
        print("-" * 60)

        expected_focal_min = 800
        expected_focal_max = 1200

        print(f"Expected range:      {expected_focal_min} - {expected_focal_max} pixels")
        print(f"Actual focal:        {focal_length:.2f} pixels")

        if expected_focal_min <= focal_length <= expected_focal_max:
            print(f"Assessment:          Within reasonable range")
        elif focal_length < expected_focal_min:
            print(f"Assessment:          Low, may be wide-angle lens")
        else:
            print(f"Assessment:          High, may be telephoto lens")

        print("\n" + "-" * 60)
        print("Distance Measurement Capability:")
        print("-" * 60)

        max_distance = (baseline * focal_length) / (1.0 * 1000)
        effective_distance = (baseline * focal_length) / (10.0 * 1000)

        print(f"Max distance:        {max_distance:.2f} m (disparity=1 pixel)")
        print(f"Effective range:     {effective_distance:.2f} m (disparity=10 pixel)")
        print(f"Recommended range:   1-{effective_distance:.0f} m")

        print("\n" + "-" * 60)
        print("Expected Performance After Calibration:")
        print("-" * 60)

        if reprojection_error < 1.0:
            print("Disparity match rate:     60-90%")
            print("Distance error:           +/- 2-5%")
            print("Depth map quality:        Smooth and continuous")
            print("Overall:                  Ready for production use")
        elif reprojection_error < 1.5:
            print("Disparity match rate:     40-60%")
            print("Distance error:           +/- 5-10%")
            print("Depth map quality:        Mostly smooth, some noise")
            print("Overall:                  Usable, but re-calibration recommended")
        else:
            print("Disparity match rate:     20-40%")
            print("Distance error:           +/- 10-20%")
            print("Depth map quality:        Noisy")
            print("Overall:                  Re-calibration strongly recommended")

        print("\n" + "=" * 60)
        print("Summary and Recommendations:")
        print("=" * 60)

        if reprojection_error < 1.0 and baseline_error < 10:
            print("\nEXCELLENT calibration quality!")
            print("\nRecommendations:")
            print("1. You can use this calibration file directly")
            print("2. Run run_calibrated_app.bat to test")
            print("3. If results are good, no need to re-calibrate")
        elif reprojection_error < 1.5:
            print("\nACCEPTABLE calibration quality, but can be improved")
            print("\nRecommendations:")
            print("1. Test current calibration first")
            print("2. If distance error is large, re-calibrate")
            print("3. When re-calibrating:")
            print("   - Collect 25-30 image pairs")
            print("   - Cover more positions (left, center, right, top, bottom)")
            print("   - Cover more distances (near, medium, far)")
            print("   - Cover more angles (front, tilted)")
        else:
            print("\nPOOR calibration quality, re-calibration strongly recommended")
            print("\nRecommendations:")
            print("1. Do NOT use current calibration file")
            print("2. Re-calibrate immediately with:")
            print("   - Clear chessboard, no reflections")
            print("   - Chessboard fully in frame")
            print("   - At least 20-25 high-quality image pairs")
            print("   - Strictly follow collection plan")
            print("   - Ensure both cameras detect successfully")

        print("\n" + "=" * 60 + "\n")

        return reprojection_error

    except FileNotFoundError:
        print(f"\nERROR: File not found: {filename}")
        return None
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == '__main__':
    evaluate_calibration()
