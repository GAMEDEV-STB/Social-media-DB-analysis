-- =====================================================
-- SOCIALSPHERE DATABASE PROJECT
-- =====================================================


-- 1. DATABASE CREATION
create database social_media_db;
use social_media_db;


-- 2. TABLE CREATION
CREATE TABLE posts (
  post_id INT AUTO_INCREMENT PRIMARY KEY,
  content VARCHAR(1000) NOT NULL,
  created_at TIMESTAMP NOT NULL,
  likes INT NOT NULL,
  comments INT NOT NULL,
  shares INT NOT NULL
);
CREATE TABLE users (
  user_id INT AUTO_INCREMENT PRIMARY KEY,
  full_name VARCHAR(100) NOT NULL,
  username VARCHAR(100) NOT NULL,
  created_at TIMESTAMP NOT NULL,
  followers INT NOT NULL
);
CREATE TABLE interactions (
  interaction_id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT,
  post_id INT,
  type CHAR(1) NOT NULL CHECK (type IN ('L', 'C', 'S')),
  created_at TIMESTAMP NOT NULL,
  FOREIGN KEY (user_id) REFERENCES users(user_id),
  FOREIGN KEY (post_id) REFERENCES posts(post_id)
);



-- 3. INSERTING SAMPLE DATA
INSERT INTO users (full_name, username, created_at, followers)
VALUES
('Emma', 'emma123', '2022-01-01 12:00:00', 100),
('Liam', 'liam456', '2022-01-02 14:00:00', 200),
('Sophia', 'sophia789', '2022-01-03 15:00:00', 150),
('Noah', 'noah101', '2022-01-04 16:00:00', 300);
INSERT INTO posts (content, created_at, likes, comments, shares)
VALUES
('Check out this cool new product!', '2022-01-01 13:00:00', 50, 10, 5),
('Had a great day at the beach!', '2022-01-02 14:30:00', 30, 5, 2),
('Just finished reading an amazing book!', '2022-01-03 15:30:00', 45, 8, 3),
('Excited for the weekend!', '2022-01-04 16:30:00', 60, 12, 6);
INSERT INTO interactions (user_id, post_id, type, created_at)
VALUES
(1, 1, 'L', '2022-01-01 13:30:00'),
(2, 2, 'L', '2022-01-02 15:00:00'),
(3, 3, 'C', '2022-01-03 16:00:00'),
(4, 1, 'S', '2022-01-04 17:00:00');



-- 4.  DATA VERIFICATION
SELECT * FROM users;
SELECT * FROM posts;
SELECT * FROM interactions;



-- 5. SQL QUERY IMPLEMENTATION
SELECT content, likes
FROM posts
ORDER BY likes DESC;

SELECT full_name, followers
FROM users
ORDER BY followers DESC
LIMIT 3;

SELECT
    users.full_name,
    posts.content,
    interactions.type
FROM interactions
JOIN users ON interactions.user_id = users.user_id
JOIN posts ON interactions.post_id = posts.post_id;

SELECT
    user_id,
    COUNT(*) AS total_interactions
FROM interactions
GROUP BY user_id;

SELECT
    user_id,
    COUNT(*) AS total_interactions
FROM interactions
GROUP BY user_id
HAVING COUNT(*) > 1;

SELECT
    SUM(likes) AS total_likes,
    MAX(likes) AS highest_likes
FROM posts;

SELECT content, likes
FROM posts
WHERE likes > (
    SELECT AVG(likes)
    FROM posts
);


-- 6. DATABASE ANALYTICS
SELECT
    content,
    likes + comments + shares AS total_engagement
FROM posts
ORDER BY total_engagement DESC;

SELECT
    AVG(likes + comments + shares) AS average_engagement
FROM posts;

SELECT
    AVG(followers) AS average_followers
FROM users;

SELECT full_name, followers
FROM users
ORDER BY followers ASC;

SELECT
    content,
    CONCAT(ROUND(likes * 100.0 / NULLIF(likes + comments + shares, 0), 2), '%') AS likes_percentage,
    CONCAT(ROUND(comments * 100.0 / NULLIF(likes + comments + shares, 0), 2), '%') AS comments_percentage,
    CONCAT(ROUND(shares * 100.0 / NULLIF(likes + comments + shares, 0), 2), '%') AS shares_percentage
FROM posts;

SELECT
    content,
    likes + comments + shares AS total_engagement
FROM posts
WHERE (likes + comments + shares) >
      (SELECT AVG(likes + comments + shares)
       FROM posts);

SELECT
    posts.post_id,
    posts.content,
    COUNT(interactions.interaction_id) AS total_interactions
FROM posts
LEFT JOIN interactions
    ON posts.post_id = interactions.post_id
GROUP BY posts.post_id, posts.content;


-- unnormalised form(UNF)
CREATE TABLE unf_social_data (
    user_id INT,
    full_name VARCHAR(100),
    username VARCHAR(100),
    post_id INT,
    content VARCHAR(1000),
    followers INT,
    likes INT,
    comments INT,
    shares INT
);
INSERT INTO unf_social_data VALUES
(1, 'Emma', 'emma123', 101, 'Hello World', 100, 50, 10, 5),
(1, 'Emma', 'emma123', 102, 'Enjoying my day', 100, 30, 5, 2),
(2, 'Liam', 'liam456', 103, 'Great weekend', 200, 60, 12, 6);
SELECT * FROM unf_social_data;

-- Converting UNF into 1NF
CREATE TABLE nf1_social_data AS
SELECT * FROM unf_social_data;
SELECT * FROM nf1_social_data;

-- Converting UNF into 1NF
CREATE TABLE nf2_users AS
SELECT DISTINCT user_id, full_name, username, followers
FROM nf1_social_data;
CREATE TABLE nf2_posts AS
SELECT user_id, post_id, content, likes, comments, shares
FROM nf1_social_data;
SELECT * FROM nf2_users;
SELECT * FROM nf2_posts;



-- Converting 2NF into 3NF
ALTER TABLE nf2_users
ADD city_id INT,
ADD city_name VARCHAR(50);
ALTER TABLE nf2_users
ADD PRIMARY KEY (user_id);
UPDATE nf2_users SET city_id = 101, city_name = 'Bangalore' WHERE user_id = 1;
UPDATE nf2_users
SET city_id = 102, city_name = 'Mysore'
WHERE user_id = 2;
SELECT * FROM nf2_users;
CREATE TABLE nf3_cities (
    city_id INT PRIMARY KEY,
    city_name VARCHAR(50) NOT NULL
);
INSERT INTO nf3_cities VALUES
(101, 'Bangalore'),
(102, 'Mysore');
ALTER TABLE nf2_users
DROP COLUMN city_name;
ALTER TABLE nf2_users
ADD CONSTRAINT fk_city
FOREIGN KEY (city_id)
REFERENCES nf3_cities(city_id);

--  Displaying final normalized tables
SELECT * FROM nf2_users;
SELECT * FROM nf3_cities;



-- databaseimplementation
SHOW CREATE TABLE interactions;
SHOW CREATE TABLE users;
SHOW CREATE TABLE posts;


-- databaseanalytics
SELECT
    content,
    likes + comments + shares AS total_engagement
FROM posts
ORDER BY total_engagement DESC;

SELECT
    AVG(likes + comments + shares) AS average_engagement
FROM posts;

SELECT AVG(followers) AS average_followers
FROM users;

SELECT full_name, followers
FROM users
ORDER BY followers ASC;

SELECT
    content,
    CONCAT(ROUND(likes * 100.0 / NULLIF(likes + comments + shares, 0), 2), '%') AS likes_percentage,
    CONCAT(ROUND(comments * 100.0 / NULLIF(likes + comments + shares, 0), 2), '%') AS comments_percentage,
    CONCAT(ROUND(shares * 100.0 / NULLIF(likes + comments + shares, 0), 2), '%') AS shares_percentage
FROM posts;

SELECT content, likes + comments + shares AS total_engagement
FROM posts
WHERE (likes + comments + shares) >
      (SELECT AVG(likes + comments + shares)
       FROM posts);
       
SELECT
    posts.post_id,
    posts.content,
    COUNT(interactions.interaction_id) AS total_interactions
FROM posts
LEFT JOIN interactions
    ON posts.post_id = interactions.post_id
GROUP BY posts.post_id, posts.content;

