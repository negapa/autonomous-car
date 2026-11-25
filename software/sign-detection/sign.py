import numpy as np 
import cv2 
# from picamera2 import Picamera2
DEVMODE = True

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
        self.ReferenceImages = ['new_right.png', 'new_forward.png', 'new_left.png','new_dont.png', 'dead_gray2.png']
        self.ReferenceTitles =  ['Right' , 'Forward',  'Left','Do Not Enter', 'Dead End']
        self.red_lower1 = np.array([0, 50, 50])
        self.red_upper1 = np.array([10, 255, 255])
        self.red_lower2 = np.array([160, 50, 50])
        self.red_upper2 = np.array([180, 255, 255])
        self.blue_lower = np.array([90, 95, 40])
        self.blue_upper = np.array([130, 255, 255])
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

    def auto_canny(self, image, sigma=0.33)  :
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
        blur = cv2.GaussianBlur(circular_roi_gray, (5,5), 0)
        min_val, max_val, _, _ = cv2.minMaxLoc(blur)
        threshold = (min_val + max_val) /2
        _ , circular_roi_bw = cv2.threshold(circular_roi_gray , threshold, 255, cv2.THRESH_BINARY)#black and white image based on threshold
        circular_roi_bw = cv2.resize(circular_roi_bw, (320,240))
        # _, circular_roi_bw = cv2.threshold(circular_roi_gray, 127, 255, cv2.THRESH_BINARY)
        if DEVMODE:
            cv2.imshow("circular_roi_bw", circular_roi_bw)
        return circular_roi_bw

    def warp_circle_roi(self, image, cnt):
        x, y, w, h = cv2.boundingRect(cnt)
        src_pts = np.float32([[x,y], 
                            [x+w ,y], 
                            [x, y+h], 
                            [x+w, y+h]])
        dst = np.float32([
            [0,0],
            [320, 0],
            [0, 240],
            [320, 240]])
        M=cv2.getPerspectiveTransform(src_pts,dst)
        warped=cv2.warpPerspective(image, M, (self.w//2, self.h//2))
        if DEVMODE:
            cv2.imshow('new', warped)
        return warped

    def for_thresh(self, image):
        warped_new_gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) 
        blur = cv2.GaussianBlur(warped_new_gray, (5,5), 0)
        min_val, max_val, _, _ = cv2.minMaxLoc(blur) #minimum and maximum pixel intensity of blur (for calculating dynamic threshold)
        threshold = (min_val + max_val) /2
        _ , thresh = cv2.threshold(warped_new_gray , threshold, 255, cv2.THRESH_BINARY)#black and white image based on threshold
        # for_edge = cv2.resize(warped_processed, (320,240))
        return thresh 


    def shape_process(self, cnt):
        peri = cv2.arcLength(cnt, True)
        approx = cv2.approxPolyDP(cnt, 0.01 * cv2.arcLength(cnt, True), True)
        area = cv2.contourArea(cnt)
        detectable = area > self.minSquareArea
        x, y, w, h = cv2.boundingRect(cnt)
        if peri != 0:
            cnt_ratio_circle = 4 * np.pi * area / (peri * peri) #if close to 1 = circle
            circle_ratio= 0.75 < cnt_ratio_circle < 1
            cnt_ratio_octagon = area / (peri * peri)
            octagon_ratio = 0.06 <= cnt_ratio_octagon <= 0.085
            cnt_square_ratio = w/h
            square_ratio= 0.8 <= cnt_square_ratio <=1.2
        circle = 0
        octagon = 0
        square = 0
        if len(approx) > 12 and detectable and circle_ratio:
        # if len(approx) > 12 and detectable:
            circle = 1
        elif len(approx)==8 and detectable and octagon_ratio:
            octagon = 1
        elif len(approx) == 4 and detectable:
            if square_ratio:
                square = 1
        return circle, octagon, square, approx
            
    def color_process(self, frame, cnt):
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        # red_mask1 = cv2.inRange(hsv, self.red_lower1, self.red_upper1)
        # red_mask2 = cv2.inRange(hsv, self.red_lower2, self.red_upper2)
        # red_mask = cv2.bitwise_or(red_mask1, red_mask2)
        # self.blue_mask = cv2.inRange(hsv, self.blue_lower, self.blue_upper)
        x, y, w, h = cv2.boundingRect(cnt)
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
            resized_img = cv2.resize(image, (self.w//2, self.h//2), interpolation=cv2.INTER_NEAREST)
            self.reference_signs.append({'img': resized_img, 'name': title})

    def distance(self, cnt):
        # area = cv2.contourArea(cnt)
        # print(f"area is {area}")
        sign_width = 8  
        focal_length = 780  
        x, y, w, h = cv2.boundingRect(cnt)  
        detected_width_pixels = w
        if detected_width_pixels > 0:
            distance = (sign_width * focal_length) / detected_width_pixels
            # print (f"distance is {int(distance)}")
            return int(distance)
        return None
    
    def get_focal_length(self, cnt):
        my_distance = 30  
        sign_width = 7.5  
        x, y, w, h = cv2.boundingRect(cnt)
        focal_length = (w * my_distance) / sign_width
        print(f"Measured Focal Length: {focal_length} pixels")
        # with my camera the output was 840

    def adjust_contrast(self, roi):
        h, s, v = cv2.split(roi)
        contrast_adjusted = cv2.convertScaleAbs(v, alpha=1.5, beta=0)
        hist_eq = cv2.equalizeHist(contrast_adjusted)
        adaptive_thresh = cv2.adaptiveThreshold(hist_eq, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2)
        final = cv2.merge([h,s,adaptive_thresh])
        return final

    def detect_square(self, OriginalFrame, approx):
        cv2.drawContours(OriginalFrame, [approx], 0, (0,0,255), 2)
        warped = self.four_point_transform(OriginalFrame, approx.reshape(4,2))
        warped_bw = self.resize_and_threshold_warped(warped)
        
        best_match2 = None
        best_diff2 = float('inf')
        diffImg2 = cv2.bitwise_xor(warped_bw, self.reference_signs[4]['img'])
        diff2 = cv2.countNonZero(diffImg2)
        # print(f"Comparing with {self.reference_signs[4]['img']}: Difference = {diff2}")
            
        if diff2 < best_diff2:
            best_match2 = 4
            best_diff2 = diff2
        if best_match2 is not None and best_diff2 < self.minDiff2:
            cv2.putText(OriginalFrame, self.reference_signs[best_match2]['name'], 
                                tuple(approx.reshape(4,2)[0]), self.font, 1, (200,0,255), 2, cv2.LINE_AA)
            # print(print(f"Matched sign: {self.reference_signs[best_match2]['name']}"))
            return self.reference_signs[best_match2]['name']
    
    def detect_circle_xor(self, frame, OriginalFrame, cnt):
        (x, y), radius = cv2.minEnclosingCircle(cnt)
        if radius > 20 and radius < 150:
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            blue_mask = cv2.inRange(hsv, self.blue_lower, self.blue_upper)
            inverted = cv2.bitwise_not(blue_mask)
            
            cv2.circle(OriginalFrame, (int(x), int(y)), int(radius), (127, 0, 255), 2)
            # print("Circle detected")
            red_pixels, blue_pixels = self.color_process(frame, cnt)
            is_red = red_pixels > blue_pixels
            if is_red:
                cv2.putText(OriginalFrame, 'Dont', (int(x), int(y) - 70), self.font, 1, (255, 255, 0), 2, cv2.LINE_AA)
                # print("Matched sign: dont")
                return 'dont'
            else:
                circular_roi_bw = self.warp_circle_roi(inverted, cnt)
                # if DEVMODE :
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
                                (int(x), int(y) - 100), self.font, 1, (200, 0, 255), 2, cv2.LINE_AA)
                    # print(f"Matched sign: {self.reference_signs[best_match]['name']}")
                    return self.reference_signs[best_match]['name']

    def detect_circle_red(self, frame, OriginalFrame, cnt):
        (x, y), radius = cv2.minEnclosingCircle(cnt)
        if radius > 20 and radius < 150:
            cv2.circle(OriginalFrame, (int(x), int(y)), int(radius), (127, 0, 255), 2)
            # print("Circle detected")
            
            red_pixels, blue_pixels = self.color_process(frame, cnt)
            is_red = red_pixels > blue_pixels

            if is_red:
                cv2.putText(OriginalFrame, 'Dont', (int(x), int(y) - 100), self.font, 1, (255, 255, 0), 2, cv2.LINE_AA)
                # print("Matched sign: dont")
                return 'dont'
    
    
    
    def detect_circle_divide(self, frame, OriginalFrame, cnt):
        (x, y), radius = cv2.minEnclosingCircle(cnt)
        if radius > 20 and radius < 150:
            cv2.circle(OriginalFrame, (int(x), int(y)), int(radius), (127, 0, 255), 2)
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            blue_mask = cv2.inRange(hsv, self.blue_lower, self.blue_upper)
            inverted = cv2.bitwise_not(blue_mask)
            circular_roi_bw = self.warp_circle_roi(inverted, cnt)
            # if DEVMODE :
            #   cv2.imshow("Processed ROI", circular_roi_bw)
            #-----------------divide function ---------------------------
            center_pattern = self.analyze_arrow_pattern(circular_roi_bw)
            if center_pattern == "straight":
                cv2.putText(OriginalFrame, 'straight', (int(x), int(y) - 100), self.font, 1, (255, 255, 0), 2, cv2.LINE_AA)
                return "straight"
            elif center_pattern == "right":
                cv2.putText(OriginalFrame, 'Go Right', (int(x), int(y) - 100), self.font, 1, (255, 255, 0), 2, cv2.LINE_AA)
                return 'right'
            elif center_pattern == "left":
                cv2.putText(OriginalFrame, 'Go left', (int(x), int(y) - 100), self.font, 1, (255, 255, 0), 2, cv2.LINE_AA)
                return 'left'
                
    def analyze_arrow_pattern(self, roi):
            # Split into 4 equal parts
            height, width = roi.shape
            mid_height = height // 2
            mid_width = width // 2
            if DEVMODE:
                cv2.imshow('roitest', roi)
            top_only= np.sum(roi[0:mid_height])
            bottom_only = np.sum(roi[mid_height:])\
            
            top_third = np.sum(roi[0:height//3, 0:width])
            middle_third = np.sum(roi[height//3:2*height//3, 0:width])
            low_third = np.sum(roi[2*height//3:height, 0:width])

            # Calculate white pixels in each quadrant
            top_left = np.sum(roi[0:mid_height, 0:mid_width])
            top_right = np.sum(roi[0:mid_height, mid_width:])
            bottom_left = np.sum(roi[mid_height:, 0:mid_width])
            bottom_right = np.sum(roi[mid_height:, mid_width:])

            # Calculate total whiteness for each condition
            top_total = top_left + top_right
            left_total = top_left + bottom_left
            right_total = top_right + bottom_right

            middle_left = np.sum(roi[height//3:2*height//3, 0:mid_width])
            middle_right = np.sum(roi[height//3:2*height//3, mid_width:width])

            way = max( middle_left, middle_right)
            left_right = max (top_third,middle_third ,low_third)
            max_accept = max (top_only, bottom_only)
            max_whiteness = max(top_total, left_total, right_total)

            # Return direction based on which pair has the most white pixels

                
            if left_right == middle_third:

                if max_whiteness == left_total:
                    if way== middle_left:
                        return 'left'
                if max_whiteness == right_total:
                    if way == middle_right:
                        return 'right'
            else:
                if max_whiteness == top_total:
                    if max_accept == top_only:
                        return 'straight'
            

            return None

    def setup_bluemask(self , OriginalFrame) :
        hsv = cv2.cvtColor(OriginalFrame, cv2.COLOR_BGR2HSV)
        blue_mask = cv2.inRange(hsv, self.blue_lower, self.blue_upper)
        return blue_mask

    def process_frame(self, frame):
        OriginalFrame = frame.copy()
        blue_mask = self.setup_bluemask(OriginalFrame)
        blue_edges = self.auto_canny(blue_mask)
        if DEVMODE :
            cv2.imshow("blue_edges" , blue_edges)
        gray = cv2.cvtColor(OriginalFrame, cv2.COLOR_BGR2GRAY)
        edges = self.auto_canny(gray)
        if DEVMODE :
            cv2.imshow("simple_edges" , edges)

        detected_signs = []
        blucontours, _ = cv2.findContours(blue_edges, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
        blusign = None
        bludist = None 
        for cnt in blucontours:
            circle= self.shape_process(cnt)[0]

            if circle:
                # sign_name = self.detect_circle_xor(frame, OriginalFrame, cnt)
                sign_name = self.detect_circle_divide(frame, OriginalFrame, cnt)
                sign_dist = self.distance(cnt)
                blusign = sign_name
                bludist = sign_dist
                
                # self.get_focal_lengthcirc(cnt)
            else:
                continue
            
        contours, _ = cv2.findContours(edges, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
        for cnt in contours:
            circle, octagon, square, approx= self.shape_process(cnt)
            
            if circle:
                if blusign is not None and bludist is not None:
                    sign_name = blusign
                    sign_dist = bludist
                else:
                    # sign_name = self.detect_circle_xor(frame, OriginalFrame, cnt)
                    sign_name = self.detect_circle_red(frame, OriginalFrame, cnt)
                    sign_dist = self.distance(cnt)
                    # self.get_focal_length(cnt)
                
            elif octagon:
                cv2.drawContours(OriginalFrame, [approx], 0, (250,0,0), 2)
                cv2.putText(OriginalFrame, 'Stop', tuple(approx.reshape(8,2)[0]), self.font, 1, (200,0,0), 2, cv2.LINE_AA)
                sign_dist = self.distance(cnt)
                sign_name = 'Stop'

            elif square:
                sign_name = self.detect_square(OriginalFrame, approx)
                sign_dist = self.distance(cnt)
                # self.get_focal_length(cnt)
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
def main():
    processor = Merge()    
    video_capture_loop(processor)

def video_capture_loop(processor):

    video  = cv2.VideoCapture(1)
    # video  = cv2.VideoCapture(0)

    # # Create windows
    # cv2.namedWindow('Main Frame', cv2.WINDOW_AUTOSIZE)
    # cv2.namedWindow('Processed ROI', cv2.WINDOW_AUTOSIZE)
    
    while True:
        # frame = cam.capture_array()
        
        ret, frame = video.read()
        # frame = cv2.resize(frame , (640,640))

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

def main2():
    from picamera2 import Picamera2

    # Create an instance of the Merge class
    sign = Merge()

    """
    Opens a video capture from camera index 1 and passes frames to process_frame
    """
    # Initialize video capture from camera index 1

    # picamsign = Picamera2(0)
    # camera_config = picamsign.create_preview_configuration(main={"size": (640, 480)}, controls={"FrameRate": 90})
    # picamsign.configure(camera_config)

    # picamsign.start()

    cam = cv2.VideoCapture(1)

    print("Video capture started. Press ESC to exit.")
    
    while True:

        _ , sframe = cam.read()

        # sframe = picamsign.capture_array()
        # sframe = cv2.cvtColor(sframe, cv2.COLOR_BGR2RGB)
        # Capture frame-by-frame
        
        # Process the captured frame
        sign.process_frame(sframe)
        
        # Display the resulting frame
        # if DEVMODE :
        #     cv2.imshow('Camera Feed', sframe)
        
        # Break the loop when ESC is pressed
        if cv2.waitKey(1) & 0xFF == 27:
            break
    
    # Release the capture and close windows
    # picamsign.stop()
    cv2.destroyAllWindows()



if __name__ == "__main__":
    main()
