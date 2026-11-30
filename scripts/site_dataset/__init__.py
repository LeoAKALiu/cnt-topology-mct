"""Shared configuration and path constants for the 3-site Stage-2 empirical pipeline (`site_dataset_v1`)."""
import os

REPO_ROOT = r'D:\cnt-exp'
REPORTS_V1_DIR = os.path.join(REPO_ROOT, 'reports', 'construction_videos', 'dataset_v1')
SHEETS_DIR = os.path.join(REPO_ROOT, 'reports', 'construction_videos', 'contact_sheets')
DATASET_V1_DIR = os.path.join(REPO_ROOT, 'data', 'site_dataset_v1')
FEATURES_V1_DIR = os.path.join(REPO_ROOT, 'data', 'features', 'site_dataset_v1')
YOLO_WEIGHTS = os.path.join(REPO_ROOT, 'data', 'models', 'yolo11l.pt')
REID_WEIGHTS = os.path.join(REPO_ROOT, 'data', 'models', 'reid', 'osnet_ain_x1_0_msmt17.pth')

GRID_DT_S = 0.200          # 5.0 FPS unified screen-time grid
GRID_TOL_S = 0.150         # max |screen_s - t_grid| to snap decoded frame onto grid slot
FMT = '%Y-%m-%d %H:%M:%S'

SUHEXI_EXCLUDED_WALL = {'L32858634'}
SUHEXI_GROUND_RETAINED = [
    'K98467919',
    'K98467934',
    'L32858653',
    'L32858679',
    'L32858681',
    'L32858686',
    'L32859191',
    'L32859255',
]

JINAN_EXCLUDED_INDOOR = {'ch26', 'ch27'}
JINAN_GROUND_RETAINED = ['ch02', 'ch04', 'ch11', 'ch12', 'ch13', 'ch14', 'ch16', 'ch18', 'ch22', 'ch32']
XIAN_EXCLUDED_WINDOWS = [
    dict(
        window_id='xian_20231217',
        site='xian',
        date='2023-12-17',
        win_start='2023-12-17 08:00:10',
        win_end='2023-12-17 08:30:00',
        cameras=['AD3361863', 'AF5939160', 'G64279480', 'J72304606', 'J72304719', 'K13341241'],
    ),
    dict(
        window_id='xian_20231224',
        site='xian',
        date='2023-12-24',
        win_start='2023-12-24 11:00:10',
        win_end='2023-12-24 11:30:00',
        cameras=['AD3361863', 'AF5939160', 'J72304585', 'J72304762', 'K13341054', 'K13341241'],
    ),
]

# Observed 30-sample YOLO11l imgsz=1280 audit over Suhexi's 10 intact tower/hook videos (2023-12-16 & 2023-12-19)
SUHEXI_TOWER_AUDIT = [
    dict(camera='K61674274', alias_cXX='', cam_name='7号楼塔吊球机', date='2023-12-16',
         rel_path='K61674274_20231216160705_20231216163700.mp4', n_samples=30,
         mean_p03=0.00, max_p03=0, nz_p03=0, mean_p05=0.00, max_p05=0, mean_p02=0.00,
         med_bbox_h_px=0.0, max_bbox_h_px=0.0, med_diff_l1=17.70,
         disposition='excluded_tower_low_workers', notes='0 detections across all 30 1-min samples; rotating PTZ'),
    dict(camera='K61674150', alias_cXX='c01', cam_name='8号楼塔吊球机', date='2023-12-16',
         rel_path='K61674150_20231216160705_20231216163700.mp4', n_samples=30,
         mean_p03=0.10, max_p03=1, nz_p03=3, mean_p05=0.03, max_p05=1, mean_p02=0.30,
         med_bbox_h_px=65.1, max_bbox_h_px=71.6, med_diff_l1=10.84,
         disposition='excluded_tower_low_workers', notes='only 3/30 mins have 1 tiny top-down person; rotating PTZ'),
    dict(camera='K61674185', alias_cXX='c03', cam_name='9号楼塔吊球机', date='2023-12-16',
         rel_path='K61674185_20231216160706_20231216163700.mp4', n_samples=30,
         mean_p03=0.00, max_p03=0, nz_p03=0, mean_p05=0.00, max_p05=0, mean_p02=0.00,
         med_bbox_h_px=0.0, max_bbox_h_px=0.0, med_diff_l1=8.72,
         disposition='excluded_tower_low_workers', notes='0 detections across all 30 1-min samples; rotating PTZ'),
    dict(camera='K61674154', alias_cXX='', cam_name='10号楼塔吊球机', date='2023-12-16',
         rel_path='K61674154_20231216160705_20231216163700.mp4', n_samples=30,
         mean_p03=0.00, max_p03=0, nz_p03=0, mean_p05=0.00, max_p05=0, mean_p02=0.00,
         med_bbox_h_px=0.0, max_bbox_h_px=0.0, med_diff_l1=7.98,
         disposition='excluded_tower_low_workers', notes='0 detections across all 30 1-min samples'),
    dict(camera='K61674143', alias_cXX='', cam_name='11号楼塔吊球机', date='2023-12-16',
         rel_path='K61674143_20231216160707_20231216163700.mp4', n_samples=30,
         mean_p03=0.00, max_p03=0, nz_p03=0, mean_p05=0.00, max_p05=0, mean_p02=0.00,
         med_bbox_h_px=0.0, max_bbox_h_px=0.0, med_diff_l1=24.11,
         disposition='excluded_tower_low_workers', notes='0 detections across all 30 samples; frequent H.264 corruption warnings'),
    dict(camera='K61674198', alias_cXX='', cam_name='幼儿园塔吊球机', date='2023-12-16',
         rel_path='K61674198_20231216160707_20231216163700.mp4', n_samples=30,
         mean_p03=0.00, max_p03=0, nz_p03=0, mean_p05=0.00, max_p05=0, mean_p02=0.07,
         med_bbox_h_px=0.0, max_bbox_h_px=0.0, med_diff_l1=23.36,
         disposition='excluded_tower_low_workers', notes='0 detections at conf>=0.3 across all 30 1-min samples'),
    dict(camera='L28997179', alias_cXX='c04', cam_name='11号楼塔吊吊钩', date='2023-12-16',
         rel_path='L28997179_20231216160706_20231216163700.mp4', n_samples=30,
         mean_p03=0.03, max_p03=1, nz_p03=1, mean_p05=0.03, max_p05=1, mean_p02=0.03,
         med_bbox_h_px=288.1, max_bbox_h_px=288.1, med_diff_l1=38.20,
         disposition='excluded_tower_low_workers', notes='only 1/30 mins has 1 person; moving crane hook breaks static node assumption'),
    dict(camera='K61674150', alias_cXX='c01', cam_name='8号楼塔吊球机(12-19)', date='2023-12-19',
         rel_path='K61674150_20231219080005_20231219083000.mp4', n_samples=30,
         mean_p03=0.00, max_p03=0, nz_p03=0, mean_p05=0.00, max_p05=0, mean_p02=0.00,
         med_bbox_h_px=0.0, max_bbox_h_px=0.0, med_diff_l1=7.67,
         disposition='excluded_tower_low_workers', notes='0 detections across all 30 1-min samples'),
    dict(camera='K61674154', alias_cXX='', cam_name='10号楼塔吊球机(12-19)', date='2023-12-19',
         rel_path='K61674154_20231219080006_20231219083000.mp4', n_samples=30,
         mean_p03=0.00, max_p03=0, nz_p03=0, mean_p05=0.00, max_p05=0, mean_p02=0.00,
         med_bbox_h_px=0.0, max_bbox_h_px=0.0, med_diff_l1=6.37,
         disposition='excluded_tower_low_workers', notes='0 detections across all 30 1-min samples'),
    dict(camera='K61674143', alias_cXX='', cam_name='11号楼塔吊球机(12-19)', date='2023-12-19',
         rel_path='K61674143_20231219080007_20231219083000.mp4', n_samples=30,
         mean_p03=0.00, max_p03=0, nz_p03=0, mean_p05=0.00, max_p05=0, mean_p02=0.00,
         med_bbox_h_px=0.0, max_bbox_h_px=0.0, med_diff_l1=28.98,
         disposition='excluded_tower_low_workers', notes='0 detections across all 30 samples; frequent H.264 corruption warnings'),
]

WINDOWS = [
    dict(
        window_id='suhexi_20231216',
        site='suhexi',
        date='2023-12-16',
        win_start='2023-12-16 16:07:10',
        win_end='2023-12-16 16:37:00',
        valid_hours=[15, 16, 17],
        cameras=SUHEXI_GROUND_RETAINED,
        require_osd_bbox=False,
    ),
    dict(
        window_id='xian_20231218',
        site='xian',
        date='2023-12-18',
        win_start='2023-12-18 08:00:10',
        win_end='2023-12-18 08:30:00',
        valid_hours=[7, 8, 9],
        cameras=['AF5939160', 'AF5939247', 'G64279480', 'J72304585', 'J72304606', 'J72304719', 'J72304762'],
        require_osd_bbox=False,
    ),
    dict(
        window_id='jinan_20231031',
        site='jinan_ch',
        date='2023-10-31',
        win_start='2023-10-31 08:00:00',
        win_end='2023-10-31 09:00:00',
        valid_hours=[7, 8, 9],
        cameras=JINAN_GROUND_RETAINED,
        require_osd_bbox=False,
    ),
]

XIAN_LABELS_CN = {
    'AD3361863': '西安-道路点位(12-17北侧/12-24西侧)',
    'AF5939160': '西安-地面点位AF5939160',
    'AF5939247': '西安-地面点位AF5939247',
    'G64279480': '西安-地面点位G64279480',
    'J72304585': 'site-XA workface-W1',
    'J72304606': '西安-门卫车辆出入口',
    'J72304719': '西安-地面点位J72304719',
    'J72304762': '西安-地面点位J72304762',
    'K13341054': '西安-地面点位K13341054',
    'K13341241': '西安-地面点位K13341241',
}

JINAN_LABELS_CN = {
    'ch02': 'site-JN-cam02-yard',
    'ch04': '3#门禁',
    'ch11': '生活区大门',
    'ch12': '现场东1',
    'ch13': '停车场',
    'ch14': '现场东2',
    'ch16': '钢筋料场',
    'ch18': '西南门内',
    'ch22': '料场1',
    'ch26': '办公二楼',
    'ch27': '办公一楼',
    'ch32': '项目部大门',
}
