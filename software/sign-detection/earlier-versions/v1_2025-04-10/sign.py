import numpy as np 
import cv2 
# from picamera2 import Picamera2


# cam = Picamera2()
# camera_config = cam.create_preview_configuration(
#     main={"size": (640, 480), "format": "RGB888"}, 
#     controls={"FrameRate": 90}
# )
# cam.configure(camera_config)

# cam.start()


class Merge :
    def __init__(self):
        self.img = None  
        self.name = None  
        self.ReferenceImages = ['new_right.png', 'new_forward.png',  'new_left.png','new_dont.png', 'dead_gray2.png']
        self.ReferenceTitles =  ['Right' , 'Forward',  'Left','Do Not Enter', 'Dead End']
        
        self.red_lower1 = np.array([0, 50, 50])
        self.red_upper1 = np.array([10, 255, 255])
        self.red_lower2 = np.array([160, 50, 50])
        self.red_upper2 = np.array([180, 255, 255])
        self.blue_lower = np.array([90, 95, 60])
        self.blue_upper = np.array([130, 255, 255])
        self.red_mask = None
        self.blue_mask = None

        self.font = cv2.FONT_HERSHEY_SIMPLEX
        self.w = 640
        self.h = 480
        self.minSquareArea = 3000
        self.minDiff = 8000
        self.minDiff2 = 19000
        
        # Initialize reference images storage
        self.reference_signs = []
        # Initialize reference images on creation
        self.readRefImages()

    def auto_canny(self, image, sigma=0.33):
        v = np.median(image)
        lower = int(max(0, (1.0 - sigma) * v))
        upper = int(min(255, (1.0 + sigma) * v))
        edged = cv2.Canny(image, lower, upper)
        return edged
    
    def process_circle_roi(self, image, center, radius):
        x, y, r = int(center[0]), int(center[1]), int(radius) 
        x1, y1, x2, y2 = x - r, y - r, x + r, y + r 

        circular_roi = image[max(y1, 0):min(y2, self.h), max(x1, 0):min(x2, self.w)] 
        mask = np.zeros(circular_roi.shape[:2], dtype=np.uint8)
        cv2.circle(mask, (r, r), r, 255, -1)
        circular_roi = cv2.bitwise_and(circular_roi, circular_roi, mask=mask)
        circular_roi_resized = cv2.resize(circular_roi, (self.w // 2, self.h // 2))
        circular_roi_gray = cv2.cvtColor(circular_roi_resized, cv2.COLOR_BGR2GRAY)
        _, circular_roi_bw = cv2.threshold(circular_roi_gray, 127, 255, cv2.THRESH_BINARY)
        return circular_roi_bw

    def shape_process(self, cnt):
        peri = cv2.arcLength(cnt, True)
        approx = cv2.approxPolyDP(cnt, 0.01 * cv2.arcLength(cnt, True), True)
        area = cv2.contourArea(cnt)
        detectable = area > self.minSquareArea
        if peri != 0:
            cnt_ratio_circle = 4 * np.pi * area / (peri * peri) #if close to 1 = circle
            circle_ratio= 0.75 < cnt_ratio_circle < 1
            cnt_ratio_octagon = area / (peri * peri)
            octagon_ratio = 0.06 <= cnt_ratio_octagon <= 0.085
        circle = 0
        octagon = 0
        square = 0
        if len(approx) > 12 and detectable and circle_ratio:
            circle = 1
        elif len(approx)==8 and detectable and octagon_ratio:
            octagon = 1
        elif len(approx) == 4 and detectable:
            square = 1
        return circle, octagon, square, approx
            
    def color_process(self, frame, cnt):
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        # red_mask1 = cv2.inRange(hsv, self.red_lower1, self.red_upper1)
        # red_mask2 = cv2.inRange(hsv, self.red_lower2, self.red_upper2)
        # red_mask = cv2.bitwise_or(red_mask1, red_mask2)
        # blue_mask = cv2.inRange(hsv, self.blue_lower, self.blue_upper)
        x, y, w, h = cv2.boundingRect(cnt)
        # roi = frame[y:y+h, x:x+w]
        roi_hsv = hsv[y:y+h, x:x+w]
        roi_hsv = self.adjust_contrast(roi_hsv)
        red_pixels = np.sum(cv2.inRange(roi_hsv, self.red_lower1, self.red_upper1)) + \
                    np.sum(cv2.inRange(roi_hsv, self.red_lower2, self.red_upper2))
        blue_pixels = np.sum(cv2.inRange(roi_hsv, self.blue_lower, self.blue_upper))
        return red_pixels, blue_pixels

    def order_points(self, pts):
        rect = np.zeros((4,2), dtype="float32")
        s = pts.sum(axis=1)
        rect[0] = pts[np.argmin(s)]
        rect[2] = pts[np.argmax(s)]
        diff = np.diff(pts, axis=1)
        rect[1] = pts[np.argmin(diff)]
        rect[3] = pts[np.argmax(diff)]
        return rect
    
    def four_point_transform(self, image, pts):
        rect = self.order_points(pts)
        (tl, tr, bl, br) = rect
        maxWidth = self.w//2
        maxHeight = self.h//2
        dst = np.array([
            [0,0],
            [maxWidth - 1, 0],
            [maxWidth - 1, maxHeight -1],
            [0, maxHeight -1]], dtype="float32")
        M = cv2.getPerspectiveTransform(rect, dst)
        warped = cv2.warpPerspective(image, M, (maxWidth, maxHeight))
        return warped

    def resize_and_threshold_warped(self, image):
        warped_new_gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) 
        blur = cv2.GaussianBlur(warped_new_gray, (5,5), 0)
        min_val, max_val, _, _ = cv2.minMaxLoc(blur)
        threshold = (min_val + max_val) /2
        _, warped_processed = cv2.threshold(warped_new_gray, threshold, 255, cv2.THRESH_BINARY)
        warped_processed = cv2.resize(warped_processed, (320,240))
        return warped_processed

    def readRefImages(self):
        self.reference_signs = []
        for img_path, title in zip(self.ReferenceImages, self.ReferenceTitles):
            image = cv2.imread(f"reference_signs/{img_path}", cv2.IMREAD_GRAYSCALE)
            if image is None:
                print(f"Unable to load image {img_path}")
                continue
            resized_img = cv2.resize(image, (self.w//2, self.h//2), interpolation=cv2.INTER_AREA)
            self.reference_signs.append({'img': resized_img, 'name': title})

    def distance(self, cnt):
        # area = cv2.contourArea(cnt)
        # print(f"area is {area}")

        sign_width = 8  
        focal_length = 360  
        x, y, w, h = cv2.boundingRect(cnt)  
        detected_width_pixels = w
        if detected_width_pixels > 0:
            distance = (sign_width * focal_length) / detected_width_pixels
            # print (f"distance is {int(distance)}")
            return int(distance)
        return None
    def distancecirc(self, cnt):
        sign_width = 8 
        focal_length = 260 
        (x, y), radius = cv2.minEnclosingCircle(cnt)
        detected_radius_pixels = radius
        if detected_radius_pixels > 0:
            distancecirc = (sign_width * focal_length) / detected_radius_pixels
            # print (f"distance is {int(distancecirc)}")
            return int(distancecirc)
        return None
    
    def get_focal_length(self, cnt):
        my_distance = 30  
        sign_width = 7.5  
        x, y, w, h = cv2.boundingRect(cnt)
        focal_length = (w * my_distance) / sign_width
        print(f"Measured Focal Length: {focal_length} pixels")
        # with my camera the output was 840
        
    def get_focal_lengthcirc(self, cnt):
        my_distance = 30  
        sign_width = 8  
        (x, y), radius = cv2.minEnclosingCircle(cnt)
        focal_lengthcirc = (radius * my_distance) / sign_width
        print(f"Measured Focal Length: {focal_lengthcirc} pixels")
        # with my camera the output was 840

    def adjust_contrast(self, roi):
        h, s, v = cv2.split(roi)
        contrast_adjusted = cv2.convertScaleAbs(v, alpha=1.5, beta=0)
        hist_eq = cv2.equalizeHist(contrast_adjusted)
        adaptive_thresh = cv2.adaptiveThreshold(hist_eq, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2)
        final = cv2.merge([h,s,adaptive_thresh])
        return final
    
    def analyze_center(self, roi, h):
        center = h // 3
        middle_slice = roi[center:2*center, :]
        if middle_slice.size == 0:
            return 0
        total_sum = np.sum(middle_slice)
        total_count = middle_slice.size
        average_whiteness = total_sum / total_count
        return average_whiteness

    

    
    # def detect_square(self, OriginalFrame, approx):
    #     cv2.drawContours(OriginalFrame, [approx], 0, (0,0,255), 2)
    #     warped = self.four_point_transform(OriginalFrame, approx.reshape(4,2))
    #     warped_bw = self.resize_and_threshold_warped(warped)
    #     diffImg2 = cv2.bitwise_xor(warped_bw, self.reference_signs[4]['img'])
    #     diff2 = cv2.countNonZero(diffImg2)
    #     if diff2 < self.minDiff:
    #         best_matchsq = self.reference_signs[4]
    #         cv2.putText(OriginalFrame, self.reference_signs[4]['name'], 
    #                             tuple(approx.reshape(4,2)[0]), self.font, 1, (200,0,255), 2, cv2.LINE_AA)
    #         print(print(f"Matched sign: {self.reference_signs[4]['name']}"))
            



    def detect_square2(self, OriginalFrame, approx):
        cv2.drawContours(OriginalFrame, [approx], 0, (0,0,255), 2)
        warped = self.four_point_transform(OriginalFrame, approx.reshape(4,2))
        warped_bw = self.resize_and_threshold_warped(warped)
        
        best_match2 = None
        best_diff2 = float('inf')
        for i, ref_sign2 in enumerate(self.reference_signs[4:7]):  
            diffImg2 = cv2.bitwise_xor(warped_bw, ref_sign2['img'])
            diff2 = cv2.countNonZero(diffImg2)
            # print(f"Comparing with {ref_sign2['name']}: Difference = {diff2}")
            
            if diff2 < best_diff2:
                best_match2 = i + 4
                best_diff2 = diff2
        if best_match2 is not None and best_diff2 < self.minDiff2:
            cv2.putText(OriginalFrame, self.reference_signs[best_match2]['name'], 
                                tuple(approx.reshape(4,2)[0]), self.font, 1, (200,0,255), 2, cv2.LINE_AA)
            # print(print(f"Matched sign: {self.reference_signs[best_match2]['name']}"))
            return self.reference_signs[best_match2]['name']
    
    def detect_circle_xor(self, frame, OriginalFrame, cnt):
        (x, y), radius = cv2.minEnclosingCircle(cnt)
        if radius > 20 and radius < 150:
            cv2.circle(OriginalFrame, (int(x), int(y)), int(radius), (127, 0, 255), 2)
            # print("Circle detected")
            
            red_pixels, blue_pixels = self.color_process(frame, cnt)
            is_red = red_pixels > blue_pixels

            if is_red:
                cv2.putText(OriginalFrame, 'Dont', (int(x), int(y) - 70), self.font, 1, (255, 255, 0), 2, cv2.LINE_AA)
                # print("Matched sign: dont")
                return 'dont'
            else:
                circular_roi_bw = self.process_circle_roi(OriginalFrame, (x, y), radius)
                # cv2.imshow("Processed ROI", circular_roi_bw)
                best_match = None
                best_diff = float('inf')
                for i, ref_sign in enumerate(self.reference_signs[:3]):  # Only first 3 signs
                    diffImg = cv2.bitwise_xor(circular_roi_bw, ref_sign['img'])
                    diff = cv2.countNonZero(diffImg)
                    # print(f"Comparing with {ref_sign['name']}: Difference = {diff}")
                    if diff < best_diff:
                        best_match = i
                        best_diff = diff
                if best_match is not None and best_diff < self.minDiff:
                    cv2.putText(OriginalFrame, self.reference_signs[best_match]['name'], 
                                (int(x), int(y) - 70), self.font, 1, (200, 0, 255), 2, cv2.LINE_AA)
                    # print(f"Matched sign: {self.reference_signs[best_match]['name']}")
                    return self.reference_signs[best_match]['name']

    def detect_circle_divide(self, frame, OriginalFrame, cnt):
        (x, y), radius = cv2.minEnclosingCircle(cnt)
        if radius > 20 and radius < 150:
            cv2.circle(OriginalFrame, (int(x), int(y)), int(radius), (127, 0, 255), 2)
            # print("Circle detected")
            
            red_pixels, blue_pixels = self.color_process(frame, cnt)
            is_red = red_pixels > blue_pixels

            if is_red:
                cv2.putText(OriginalFrame, 'Dont', (int(x), int(y) - 70), self.font, 1, (255, 255, 0), 2, cv2.LINE_AA)
                # print("Matched sign: dont")
                return 'dont'
            else:
                circular_roi_bw = self.process_circle_roi(OriginalFrame, (x, y), radius)
                # cv2.imshow("Processed ROI", circular_roi_bw)
                #-----------------divide function ---------------------------
                center_pattern = self.analyze_arrow_pattern(circular_roi_bw)
                if center_pattern == "straight":
                    cv2.putText(OriginalFrame, 'straight', (int(x), int(y) - 70), self.font, 1, (255, 255, 0), 2, cv2.LINE_AA)
                    # print ("straight")
                    return "straight"
                elif center_pattern == "right":
                    cv2.putText(OriginalFrame, 'Go Right', (int(x), int(y) - 70), self.font, 1, (255, 255, 0), 2, cv2.LINE_AA)
                    # print ("right")
                    return 'right'
                elif center_pattern == "left":
                    cv2.putText(OriginalFrame, 'Go left', (int(x), int(y) - 70), self.font, 1, (255, 255, 0), 2, cv2.LINE_AA)
                    # print("left")
                    return 'left'
                
    def analyze_arrow_pattern(self, roi):
            # height, width = roi.shape
            # mid_height = height // 2
            # third_width = width // 3

            # # Calculate white pixels in each quadrant
            # segment00 = np.sum(roi[0:mid_height, 0:mid_width])
            # top_right = np.sum(roi[0:mid_height, mid_width:])
            # bottom_left = np.sum(roi[mid_height:, 0:mid_width])
            # bottom_right = np.sum(roi[mid_height:, mid_width:])

            # # Calculate total whiteness for each condition
            # top_total = top_left + top_right
            # left_total = top_left + bottom_left
            # right_total = top_right + bottom_right

            # # Find which condition has the highest whiteness
            # max_whiteness = max(top_total, left_total, right_total)

            # # Return direction based on which pair has the most white pixels
            # if max_whiteness == top_total:
            #     return 'straight'
            # elif max_whiteness == left_total:
            #     return 'left'
            # elif max_whiteness == right_total:
            #     return 'right'

            # return None


            # Split into 4 equal parts
            height, width = roi.shape
            mid_height = height // 2
            mid_width = width // 2

            # Calculate white pixels in each quadrant
            top_left = np.sum(roi[0:mid_height, 0:mid_width])
            top_right = np.sum(roi[0:mid_height, mid_width:])
            bottom_left = np.sum(roi[mid_height:, 0:mid_width])
            bottom_right = np.sum(roi[mid_height:, mid_width:])

            # Calculate total whiteness for each condition
            top_total = top_left + top_right
            left_total = top_left + bottom_left
            right_total = top_right + bottom_right

            # Find which condition has the highest whiteness
            max_whiteness = max(top_total, left_total, right_total)

            # Return direction based on which pair has the most white pixels
            if max_whiteness == top_total:
                return 'straight'
            elif max_whiteness == left_total:
                return 'left'
            elif max_whiteness == right_total:
                return 'right'

            return None
    
    def process_frame(self, frame):

        OriginalFrame = frame.copy()
        gray = cv2.cvtColor(OriginalFrame, cv2.COLOR_BGR2GRAY)
        edges = self.auto_canny(gray)
        # cv2.imshow("edges" , edges)
        contours, _ = cv2.findContours(edges, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
        detected_signs = []
        for cnt in contours:
            # approx = cv2.approxPolyDP(cnt, 0.01 * cv2.arcLength(cnt, True), True)
            # area = cv2.contourArea(cnt)
            circle, octagon, square, approx= self.shape_process(cnt)
            
            if circle:
                # self.detect_circle_xor(frame, OriginalFrame, cnt)
                # circlic_signs = self.detect_cricle_divide(frame, OriginalFrame, cnt)
                # circlic_dists = self.distancecirc(cnt)
                # out = (circlic_signs , circlic_dists)
                # if out is not None :
                #     print(out)
                #     return out
                # sign_name = self.detect_circle_xor(frame, OriginalFrame, cnt, approx)
                sign_name = self.detect_circle_divide(frame, OriginalFrame, cnt)
                sign_dist = self.distancecirc(cnt)
                # self.get_focal_lengthcirc(cnt)
                
            elif octagon:
                cv2.drawContours(OriginalFrame, [approx], 0, (250,0,0), 2)
                cv2.putText(OriginalFrame, 'Stop', tuple(approx.reshape(8,2)[0]), self.font, 1, (200,0,0), 2, cv2.LINE_AA)
                # oct_dist = self.distancecirc(cnt)
                # # print("Matched sign: stop")
                # out2 = ('stop' , oct_dist)
                # if out2 is not None :
                #     print(out2)
                #     return out2
                sign_dist = self.distancecirc(cnt)
                sign_name = 'Stop'


            elif square:
                # squ = self.detect_square2(OriginalFrame, approx)
                # squ_dist = self.distance(cnt)
                # # self.get_focal_length(cnt)
                # out3 = (squ , squ_dist )
                # if out3 is not None :
                #     print(out3)
                #     return out3
                sign_name = self.detect_square2(OriginalFrame, approx)
                sign_dist = self.distance(cnt)

            else:
                continue

            if sign_name is not None and sign_dist is not None:
                detected_signs.append((sign_name, sign_dist))
            
        if detected_signs:
            closest_sign = min(detected_signs, key=lambda x: x[1])
            print("from sign:", closest_sign)
            return closest_sign
        else:
            print("from sign:", None)
            return None
            

        cv2.imshow("Main Frame", OriginalFrame)
def main():
    processor = Merge()    
    video_capture_loop(processor)

def video_capture_loop(processor):

    # video  = cv2.VideoCapture(1)
    video  = cv2.VideoCapture(0)

    # Create windows
    cv2.namedWindow('Main Frame', cv2.WINDOW_AUTOSIZE)
    cv2.namedWindow('Processed ROI', cv2.WINDOW_AUTOSIZE)
    
    while True:
        # frame = cam.capture_array()
        
        ret, frame = video.read()
        frame = cv2.resize(frame , (640,640))

        if not ret:
            print('Unable to capture video')
            break
            
        # Process the frame
        processor.process_frame(frame)
        
        # Check for exit condition
        if cv2.waitKey(1) & 0xFF == 27:  # Press 'Esc' to exit
            break
    
    # Cleanup
    # cam.stop()
    video.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()