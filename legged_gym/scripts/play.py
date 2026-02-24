# import sys
# from legged_gym import LEGGED_GYM_ROOT_DIR
# import os
# import sys

# import isaacgym
# from isaacgym import gymapi
# from legged_gym.envs import *
# from legged_gym.utils import  get_args, export_policy_as_jit, task_registry, Logger

# import numpy as np
# import torch
# from tqdm import tqdm
# import cv2
# from datetime import datetime


# def play(args):
#     env_cfg, train_cfg = task_registry.get_cfgs(name=args.task)
#     # override some parameters for testing
#     # env_cfg.env.num_envs = min(env_cfg.env.num_envs, 1)
#     env_cfg.env.num_envs = 100
#     env_cfg.env.episode_length_s = 50 # 50 seconds
#     env_cfg.terrain.num_rows = 10
#     env_cfg.terrain.num_cols = 5
#     env_cfg.terrain.curriculum = False
#     env_cfg.terrain.max_init_terrain_level = 9
#     env_cfg.noise.add_noise = True
#     env_cfg.domain_rand.randomize_friction = True
#     env_cfg.domain_rand.randomize_base_mass = True
#     env_cfg.domain_rand.randomize_base_com = True
#     env_cfg.domain_rand.randomize_pd_gains = True
#     env_cfg.domain_rand.randomize_link_mass = True
#     env_cfg.commands.resampling_time=10000000.0
#     env_cfg.domain_rand.push_robots = True
#     env_cfg.domain_rand.push_towards_goal = False

#     env_cfg.env.test = True

#     # 环境地形类型及比例，类型数组，元素对应地形类型[波纹，斜坡，上楼梯，下楼梯，障碍物，平面]
#     env_cfg.terrain.terrain_proportions = [0.0, 0.0, 1.0, 0.0, 0.0, 0.0]
#     # ## terrain types: [smooth slope, rough slope, stairs up, stairs down, discrete]
#     # env_cfg.terrain.terrain_proportions = [0.0, 0.0, 1.0, 0.0, 0.0]

#     # prepare environment
#     env, _ = task_registry.make_env(name=args.task, args=args, env_cfg=env_cfg)
#     obs = env.get_observations()
#     # load policy
#     train_cfg.runner.resume = True
#     ppo_runner, train_cfg = task_registry.make_alg_runner(env=env, name=args.task, args=args, train_cfg=train_cfg)
#     policy = ppo_runner.get_inference_policy(device=env.device)
#     estimator = ppo_runner.get_estimator_inference_policy(device=env.device)

#     # export policy as a jit module (used to run it from C++)
#     if EXPORT_POLICY:
#         path = os.path.join(LEGGED_GYM_ROOT_DIR, 'logs', train_cfg.runner.experiment_name, 'exported', 'policies')
#         export_policy_as_jit(ppo_runner.alg.actor_critic, ppo_runner.alg.estimator, path)
#         # export_policy_as_jit(ppo_runner.alg.actor_critic, path)
#         print('Exported policy as jit script to: ', path)
#     logger = Logger(env.dt)
#     robot_index = 0 # which robot is used for logging
#     joint_index = 2 # which joint is used for logging
#     stop_state_log = 400 # number of steps before plotting states
#     stop_rew_log = 800 # number of steps before print average episode rewards
#     camera_position = np.array(env_cfg.viewer.pos, dtype=np.float64)
#     camera_vel = np.array([1., 1., 0.])
#     camera_direction = np.array(env_cfg.viewer.lookat) - np.array(env_cfg.viewer.pos)
#     img_idx = 0
#     env.commands[:, 0]=1.0 # 0.8
#     env.commands[:, 1]=0.
#     env.commands[:, 2]=0.0

#     if RECORD_FRAMES:
#             camera_properties = gymapi.CameraProperties()
#             camera_properties.width = 1920
#             camera_properties.height = 1080
#             h1 = env.gym.create_camera_sensor(env.envs[0], camera_properties)
#             # camera_offset = gymapi.Vec3(1.3, -1.3, 1.5)
#             # camera_rotation = gymapi.Quat.from_axis_angle(gymapi.Vec3(-0.3, 0.3, 1),
#             #                                             np.deg2rad(135))
#             camera_offset = gymapi.Vec3(-1.3, -1.3, 0.7)
#             camera_rotation = gymapi.Quat.from_axis_angle(gymapi.Vec3(-0.3, 0.3, 1),
#                                                         np.deg2rad(45))
#             actor_handle = env.gym.get_actor_handle(env.envs[0], 0)
#             body_handle = env.gym.get_actor_rigid_body_handle(env.envs[0], actor_handle, 0)
#             env.gym.attach_camera_to_body(
#                 h1, env.envs[0], body_handle,
#                 gymapi.Transform(camera_offset, camera_rotation),
#                 gymapi.FOLLOW_POSITION)

#             fourcc = cv2.VideoWriter_fourcc(*"mp4v")
#             video_dir = os.path.join(LEGGED_GYM_ROOT_DIR, 'videos')
#             experiment_dir = os.path.join(LEGGED_GYM_ROOT_DIR, 'videos', run_name)
#             dir = os.path.join(experiment_dir, datetime.now().strftime('%b%d_%H-%M-%S') + save_name + '.mp4')
#             if not os.path.exists(video_dir):
#                 os.mkdir(video_dir)
#             if not os.path.exists(experiment_dir):
#                 os.mkdir(experiment_dir)
#             video = cv2.VideoWriter(dir, fourcc, 50.0, (1920, 1080))

#     success_buf = torch.zeros((env.num_envs, ), device=env.device, dtype=torch.bool)
#     record_idx = torch.zeros((env.num_envs, ), device=env.device, dtype=torch.bool)
#     for i in tqdm(range(int(env.max_episode_length))):

#         latent, vel = estimator(obs[:, train_cfg.estimator.prop_start - train_cfg.estimator.history_len * train_cfg.estimator.prop_dim : train_cfg.estimator.prop_start])
#         estimation = torch.cat([latent, vel], dim = 1).detach()
#         obs = torch.cat([obs[:, : train_cfg.estimator.priv_start], estimation], dim = 1)
#         # breakpoint()
#         actions = policy(obs.detach())
#         obs, _, rews, dones, infos = env.step(actions.detach())
#         # print(obs[0])
#         # print(env.commands)
#         env.commands[:, 0]=1.0 # 0.8
#         env.commands[:, 1]=0.0
#         env.commands[:, 2]=0.0

#         record_idx |= dones
#         # distance = torch.norm(env.root_states[:, :2] - env.env_origins[:, :2], dim=1)
#         # distance_threshold = env.terrain.env_length / 2
#         # success_buf[~record_idx] |= (distance > distance_threshold)[~record_idx]

#         if RECORD_FRAMES:
#             env.gym.fetch_results(env.sim, True)
#             env.gym.step_graphics(env.sim)
#             env.gym.render_all_camera_sensors(env.sim)
#             img = env.gym.get_camera_image(env.sim, env.envs[0], h1, gymapi.IMAGE_COLOR)
#             # breakpoint()
#             img = np.reshape(img, (1080, 1920, 4))
#             img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
#             video.write(img[..., :3])        

#         if MOVE_CAMERA:
#             camera_position += camera_vel * env.dt
#             env.set_camera(camera_position, camera_position + camera_direction)

#         if i < stop_state_log:
#             logger.log_states(
#                 {
#                     'dof_pos_target': actions[robot_index, joint_index].item() * env.cfg.control.action_scale,
#                     'dof_pos': env.dof_pos[robot_index, joint_index].item(),
#                     'dof_vel': env.dof_vel[robot_index, joint_index].item(),
#                     'dof_torque': env.torques[robot_index, joint_index].item(),
#                     'command_x': env.commands[robot_index, 0].item(),
#                     'command_y': env.commands[robot_index, 1].item(),
#                     'command_yaw': env.commands[robot_index, 2].item(),
#                     'base_vel_x': env.base_lin_vel[robot_index, 0].item(),
#                     'base_vel_y': env.base_lin_vel[robot_index, 1].item(),
#                     'base_vel_z': env.base_lin_vel[robot_index, 2].item(),
#                     'base_vel_yaw': env.base_ang_vel[robot_index, 2].item(),
#                     'contact_forces_z': env.contact_forces[robot_index, env.feet_indices, 2].cpu().numpy()
#                 }
#             )
#         elif i==stop_state_log:
#             logger.plot_states()
#         if  0 < i < stop_rew_log:
#             if infos["episode"]:
#                 num_episodes = torch.sum(env.reset_buf).item()
#                 if num_episodes>0:
#                     logger.log_rewards(infos["episode"], num_episodes)
#         elif i==stop_rew_log:
#             logger.print_rewards()

#     if RECORD_FRAMES:
#         video.release()

#     print(success_buf.sum())

# if __name__ == '__main__':
#     EXPORT_POLICY = True
#     RECORD_FRAMES = True
#     MOVE_CAMERA = False

#     args = get_args()
#     run_name = args.load_run
#     save_name = args.load_run + "-discrete9-1.0-16k"
#     play(args)


import sys
from legged_gym import LEGGED_GYM_ROOT_DIR
import os
import sys

import isaacgym
from isaacgym import gymapi
from legged_gym.envs import *
from legged_gym.utils import  get_args, export_policy_as_jit, task_registry, Logger

import numpy as np
import torch
from tqdm import tqdm
import cv2
from datetime import datetime


def play(args):
    env_cfg, train_cfg = task_registry.get_cfgs(name=args.task)
    # override some parameters for testing
    # env_cfg.env.num_envs = min(env_cfg.env.num_envs, 1)
    env_cfg.env.num_envs = 2
    env_cfg.env.episode_length_s = 50 # 50 seconds
    env_cfg.terrain.num_rows = 4
    env_cfg.terrain.num_cols = 4
    env_cfg.terrain.curriculum = False
    env_cfg.terrain.max_init_terrain_level = 9
    env_cfg.noise.add_noise = True
    env_cfg.domain_rand.randomize_friction = True
    env_cfg.domain_rand.randomize_base_mass = True
    env_cfg.domain_rand.randomize_base_com = True
    env_cfg.domain_rand.randomize_pd_gains = True
    env_cfg.domain_rand.randomize_link_mass = True
    env_cfg.commands.resampling_time=10000000.0
    env_cfg.domain_rand.push_robots = True
    env_cfg.domain_rand.push_towards_goal = False

    env_cfg.env.test = True

    # 环境地形类型及比例，类型数组，元素对应地形类型[波纹，斜坡，上楼梯，下楼梯，障碍物，平面]
    env_cfg.terrain.terrain_proportions = [0.0, 0.0, 1.0, 0.0, 0.0, 0.0]
    # ## terrain types: [smooth slope, rough slope, stairs up, stairs down, discrete]
    # env_cfg.terrain.terrain_proportions = [0.0, 0.0, 1.0, 0.0, 0.0]

    # prepare environment
    env, _ = task_registry.make_env(name=args.task, args=args, env_cfg=env_cfg)
    obs = env.get_observations()
    # load policy
    train_cfg.runner.resume = True
    ppo_runner, train_cfg = task_registry.make_alg_runner(env=env, name=args.task, args=args, train_cfg=train_cfg)
    policy = ppo_runner.get_inference_policy(device=env.device)
    estimator = ppo_runner.get_estimator_inference_policy(device=env.device)

    # export policy as a jit module (used to run it from C++)
    if EXPORT_POLICY:
        path = os.path.join(LEGGED_GYM_ROOT_DIR, 'logs', train_cfg.runner.experiment_name, 'exported', 'policies')
        export_policy_as_jit(ppo_runner.alg.actor_critic, ppo_runner.alg.estimator, path)
        # export_policy_as_jit(ppo_runner.alg.actor_critic, path)
        print('Exported policy as jit script to: ', path)
    logger = Logger(env.dt)
    robot_index = 0 # which robot is used for logging
    joint_index = 2 # which joint is used for logging
    stop_state_log = 400 # number of steps before plotting states
    stop_rew_log = 800 # number of steps before print average episode rewards
    camera_position = np.array(env_cfg.viewer.pos, dtype=np.float64)
    camera_vel = np.array([1., 1., 0.])
    camera_direction = np.array(env_cfg.viewer.lookat) - np.array(env_cfg.viewer.pos)
    img_idx = 0
    env.commands[:, 0]=1.0 # 0.8
    env.commands[:, 1]=0.
    env.commands[:, 2]=0.0

    if RECORD_FRAMES:
            camera_properties = gymapi.CameraProperties()
            camera_properties.width = 1920
            camera_properties.height = 1080
            h1 = env.gym.create_camera_sensor(env.envs[0], camera_properties)
            # camera_offset = gymapi.Vec3(1.3, -1.3, 1.5)
            # camera_rotation = gymapi.Quat.from_axis_angle(gymapi.Vec3(-0.3, 0.3, 1),
            #                                             np.deg2rad(135))
            camera_offset = gymapi.Vec3(-1.3, -1.3, 0.7)
            camera_rotation = gymapi.Quat.from_axis_angle(gymapi.Vec3(-0.3, 0.3, 1),
                                                        np.deg2rad(45))
            actor_handle = env.gym.get_actor_handle(env.envs[0], 0)
            body_handle = env.gym.get_actor_rigid_body_handle(env.envs[0], actor_handle, 0)
            env.gym.attach_camera_to_body(
                h1, env.envs[0], body_handle,
                gymapi.Transform(camera_offset, camera_rotation),
                gymapi.FOLLOW_POSITION)

            fourcc = cv2.VideoWriter_fourcc(*"mp4v")
            video_dir = os.path.join(LEGGED_GYM_ROOT_DIR, 'videos')
            experiment_dir = os.path.join(LEGGED_GYM_ROOT_DIR, 'videos', run_name)
            dir = os.path.join(experiment_dir, datetime.now().strftime('%b%d_%H-%M-%S') + save_name + '.mp4')
            if not os.path.exists(video_dir):
                os.mkdir(video_dir)
            if not os.path.exists(experiment_dir):
                os.mkdir(experiment_dir)
            video = cv2.VideoWriter(dir, fourcc, 50.0, (1920, 1080))

    success_buf = torch.zeros((env.num_envs, ), device=env.device, dtype=torch.bool)
    record_idx = torch.zeros((env.num_envs, ), device=env.device, dtype=torch.bool)
    for i in tqdm(range(int(env.max_episode_length))):

        latent, vel = estimator(obs[:, train_cfg.estimator.prop_start - train_cfg.estimator.history_len * train_cfg.estimator.prop_dim : train_cfg.estimator.prop_start])
        estimation = torch.cat([latent, vel], dim = 1).detach()
        obs = torch.cat([obs[:, : train_cfg.estimator.priv_start], estimation], dim = 1)
        # breakpoint()
        actions = policy(obs.detach())
        obs, _, rews, dones, infos = env.step(actions.detach())
        env.commands[:, 0]=1.0 # 0.8
        env.commands[:, 1]=0.0
        env.commands[:, 2]=0.0

        record_idx |= dones
        # distance = torch.norm(env.root_states[:, :2] - env.env_origins[:, :2], dim=1)
        # distance_threshold = env.terrain.env_length / 2
        # success_buf[~record_idx] |= (distance > distance_threshold)[~record_idx]

        if RECORD_FRAMES:
            env.gym.fetch_results(env.sim, True)
            env.gym.step_graphics(env.sim)
            env.gym.render_all_camera_sensors(env.sim)
            img = env.gym.get_camera_image(env.sim, env.envs[0], h1, gymapi.IMAGE_COLOR)
            img = np.reshape(img, (1080, 1920, 4))
            img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
            video.write(img[..., :3])        

        if MOVE_CAMERA:
            camera_position += camera_vel * env.dt
            env.set_camera(camera_position, camera_position + camera_direction)

        if i < stop_state_log:
            logger.log_states(
                {
                    'dof_pos_target': actions[robot_index, joint_index].item() * env.cfg.control.action_scale,
                    'dof_pos': env.dof_pos[robot_index, joint_index].item(),
                    'dof_vel': env.dof_vel[robot_index, joint_index].item(),
                    'dof_torque': env.torques[robot_index, joint_index].item(),
                    'command_x': env.commands[robot_index, 0].item(),
                    'command_y': env.commands[robot_index, 1].item(),
                    'command_yaw': env.commands[robot_index, 2].item(),
                    'base_vel_x': env.base_lin_vel[robot_index, 0].item(),
                    'base_vel_y': env.base_lin_vel[robot_index, 1].item(),
                    'base_vel_z': env.base_lin_vel[robot_index, 2].item(),
                    'base_vel_yaw': env.base_ang_vel[robot_index, 2].item(),
                    'contact_forces_z': env.contact_forces[robot_index, env.feet_indices, 2].cpu().numpy()
                }
            )
        elif i==stop_state_log:
            logger.plot_states()
        if  0 < i < stop_rew_log:
            if infos["episode"]:
                num_episodes = torch.sum(env.reset_buf).item()
                if num_episodes>0:
                    logger.log_rewards(infos["episode"], num_episodes)
        elif i==stop_rew_log:
            logger.print_rewards()

    if RECORD_FRAMES:
        video.release()

    print(success_buf.sum())

if __name__ == '__main__':
    EXPORT_POLICY = True
    RECORD_FRAMES = True
    MOVE_CAMERA = False

    args = get_args()
    run_name = args.load_run
    save_name = args.load_run + "-discrete9-1.0-16k"
    play(args)